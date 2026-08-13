{{/* Expand chart name */}}
{{- define "fashion-mnist.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/* Fullname template */}}
{{- define "fashion-mnist.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/* Common labels */}}
{{- define "fashion-mnist.labels" -}}
helm.sh/chart: {{ include "fashion-mnist.name" . }}-{{ .Chart.Version | replace "+" "_" }}
{{ include "fashion-mnist.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/* Selector labels */}}
{{- define "fashion-mnist.selectorLabels" -}}
app.kubernetes.io/name: {{ include "fashion-mnist.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "fashion-mnist.backendSelectorLabels" -}}
{{ include "fashion-mnist.selectorLabels" . }}
app.kubernetes.io/component: backend
{{- end }}

{{- define "fashion-mnist.frontendSelectorLabels" -}}
{{ include "fashion-mnist.selectorLabels" . }}
app.kubernetes.io/component: frontend
{{- end }}
