{{/*
Small named templates, reused by every file in templates/. A file starting with _ is never
sent to the cluster.
*/}}

{{/* Labels on every object. "instance" is the release name: it keeps dev and staging apart. */}}
{{- define "app.labels" -}}
app.kubernetes.io/name: infra-ascent-app
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end }}

{{/* The subset used to find pods. It must never change after the first install. */}}
{{- define "app.selectorLabels" -}}
app.kubernetes.io/name: infra-ascent-app
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
