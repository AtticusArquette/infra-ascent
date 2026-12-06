"""Tests for scripts/still_running.py, against moto's in-process fake AWS."""

import json

import boto3
from moto import mock_aws

from scripts import still_running

REGIONS = "eu-west-2,us-east-1"


def make_leftovers():
    """Create one of each costly thing in London, the kind of mess a half-finished
    terraform destroy leaves behind."""
    ec2 = boto3.client("ec2", region_name="eu-west-2")
    image_id = ec2.describe_images()["Images"][0]["ImageId"]  # moto ships fake AMIs
    ec2.run_instances(ImageId=image_id, InstanceType="t3.micro", MinCount=1, MaxCount=1)

    vpc_id = ec2.create_vpc(CidrBlock="10.0.0.0/16")["Vpc"]["VpcId"]
    subnet_id = ec2.create_subnet(VpcId=vpc_id, CidrBlock="10.0.1.0/24")["Subnet"]["SubnetId"]
    eip_for_nat = ec2.allocate_address(Domain="vpc")["AllocationId"]
    ec2.create_nat_gateway(SubnetId=subnet_id, AllocationId=eip_for_nat)

    ec2.allocate_address(Domain="vpc")  # a second EIP, attached to nothing
    ec2.create_volume(AvailabilityZone="eu-west-2a", Size=8)

    boto3.client("eks", region_name="eu-west-2").create_cluster(
        name="ascent-lab",
        roleArn="arn:aws:iam::123456789012:role/eks",
        resourcesVpcConfig={"subnetIds": [subnet_id]},
    )


@mock_aws
def test_clean_account_finds_nothing(capsys):
    assert still_running.main(["--regions", REGIONS, "--fail-on-findings"]) == 0
    assert "Nothing found in 2 Region(s)" in capsys.readouterr().out


@mock_aws
def test_finds_each_kind_of_leftover(capsys):
    make_leftovers()
    assert still_running.main(["--regions", REGIONS, "--json"]) == 0
    findings = json.loads(capsys.readouterr().out)
    kinds = {f["kind"] for f in findings}
    assert kinds == {"ec2-instance", "nat-gateway", "elastic-ip", "ebs-volume", "eks-cluster"}
    assert {f["region"] for f in findings} == {"eu-west-2"}  # nothing invented in us-east-1


@mock_aws
def test_eip_used_by_nat_gateway_is_not_reported():
    make_leftovers()
    session = boto3.Session()
    eips = list(still_running.unattached_elastic_ips(session, "eu-west-2"))
    assert len(eips) == 1  # two allocated, but one is in use by the NAT gateway


@mock_aws
def test_fail_on_findings_exits_2():
    make_leftovers()
    assert still_running.main(["--regions", REGIONS, "--fail-on-findings"]) == 2


@mock_aws
def test_terminated_instances_are_ignored():
    ec2 = boto3.client("ec2", region_name="eu-west-2")
    image_id = ec2.describe_images()["Images"][0]["ImageId"]
    inst = ec2.run_instances(ImageId=image_id, InstanceType="t3.micro", MinCount=1, MaxCount=1)
    ec2.terminate_instances(InstanceIds=[inst["Instances"][0]["InstanceId"]])
    found = list(still_running.running_instances(boto3.Session(), "eu-west-2"))
    assert found == []


@mock_aws
def test_one_failing_check_does_not_hide_the_others(monkeypatch):
    make_leftovers()

    def broken(session, region):
        raise still_running.ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "nope"}}, "ListClusters"
        )
        yield  # makes this a generator, like the real checks

    monkeypatch.setattr(still_running, "CHECKS", [still_running.running_instances, broken])
    findings, errors = still_running.sweep(boto3.Session(), ["eu-west-2"])
    assert [f.kind for f in findings] == ["ec2-instance"]
    assert len(errors) == 1 and "AccessDenied" in errors[0]
