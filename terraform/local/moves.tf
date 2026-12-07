# Day 7 refactor: the network resources moved into module.network, and the subnets
# switched from count (index 0, 1) to for_each (key = AZ name).
#
# Without these blocks Terraform sees 13 resources deleted (old addresses) and 13 new ones
# (new addresses): it would destroy and rebuild the whole network. A moved block says
# "same real object, new address", so the plan only renames entries in state.
#
# Keep them until every state that used the old addresses has been applied (here: one),
# then they can be deleted. Modules shared with other teams keep them much longer.

moved {
  from = aws_vpc.main
  to   = module.network.aws_vpc.main
}

moved {
  from = aws_internet_gateway.main
  to   = module.network.aws_internet_gateway.main
}

moved {
  from = aws_route_table.public
  to   = module.network.aws_route_table.public
}

moved {
  from = aws_route_table.private
  to   = module.network.aws_route_table.private
}

moved {
  from = aws_security_group.app
  to   = module.network.aws_security_group.app
}

# count index -> for_each key. Index 0 was eu-west-2a and index 1 was eu-west-2b.
moved {
  from = aws_subnet.public[0]
  to   = module.network.aws_subnet.public["eu-west-2a"]
}

moved {
  from = aws_subnet.public[1]
  to   = module.network.aws_subnet.public["eu-west-2b"]
}

moved {
  from = aws_subnet.private[0]
  to   = module.network.aws_subnet.private["eu-west-2a"]
}

moved {
  from = aws_subnet.private[1]
  to   = module.network.aws_subnet.private["eu-west-2b"]
}

moved {
  from = aws_route_table_association.public[0]
  to   = module.network.aws_route_table_association.public["eu-west-2a"]
}

moved {
  from = aws_route_table_association.public[1]
  to   = module.network.aws_route_table_association.public["eu-west-2b"]
}

moved {
  from = aws_route_table_association.private[0]
  to   = module.network.aws_route_table_association.private["eu-west-2a"]
}

moved {
  from = aws_route_table_association.private[1]
  to   = module.network.aws_route_table_association.private["eu-west-2b"]
}
