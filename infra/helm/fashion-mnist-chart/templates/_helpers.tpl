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

{{- define "fashion-mnist.imageRef" -}}
{{- if and .digest (ne .digest "") -}}
{{- printf "%s@%s" .repository .digest -}}
{{- else -}}
{{- printf "%s:%s" .repository (.tag | default "v1") -}}
{{- end -}}
{{- end }}

{{- define "fashion-mnist.pullPolicy" -}}
{{- if and .digest (ne .digest "") -}}Always{{- else -}}{{ .pullPolicy }}{{- end -}}
{{- end }}

{{- define "fashion-mnist.podPlacement" -}}
terminationGracePeriodSeconds: 30
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: kubernetes.io/hostname
    whenUnsatisfiable: ScheduleAnyway
    labelSelector:
      matchLabels:
{{ . | indent 8 }}
affinity:
  podAntiAffinity:
    preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 100
        podAffinityTerm:
          topologyKey: kubernetes.io/hostname
          labelSelector:
            matchLabels:
{{ . | indent 14 }}
{{- end }}

{{- define "fashion-mnist.containerSecurityContext" -}}
allowPrivilegeEscalation: false
readOnlyRootFilesystem: true
runAsNonRoot: true
runAsUser: 10001
runAsGroup: 10001
capabilities:
  drop:
    - ALL
seccompProfile:
  type: RuntimeDefault
{{- end }}
