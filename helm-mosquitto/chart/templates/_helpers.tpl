{{- define "mosquitto.fullname" -}}
{{- if contains "mosquitto" .Release.Name -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "mosquitto.selectorLabels" -}}
app.kubernetes.io/name: mosquitto
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "mosquitto.labels" -}}
{{ include "mosquitto.selectorLabels" . }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}

{{/* true when a value is true or the string "true" (agent parameters are strings) */}}
{{- define "mosquitto.isTrue" -}}
{{- if eq (toString .) "true" -}}true{{- end -}}
{{- end -}}

{{- define "mosquitto.port" -}}
{{- $port := int .Values.listener.port -}}
{{- if or (lt $port 1024) (gt $port 65535) -}}
{{- fail (printf "listener.port must be between 1024 and 65535 (got %v): the broker runs without capabilities" .Values.listener.port) -}}
{{- end -}}
{{- $port -}}
{{- end -}}

{{- define "mosquitto.image" -}}
{{- if .Values.image.digest -}}
{{- printf "%s:%s@%s" .Values.image.repository .Values.image.tag .Values.image.digest -}}
{{- else -}}
{{- printf "%s:%s" .Values.image.repository .Values.image.tag -}}
{{- end -}}
{{- end -}}

{{/*
Pod securityContext. runAsNonRoot needs a numeric non-root UID:
- OpenShift (API group security.openshift.io/v1 present): no runAsUser,
  runAsGroup and fsGroup. The restricted SCC assigns them from the
  namespace's UID range and rejects fixed IDs. The image must then work with
  any UID in group 0: it writes only /mosquitto/data (volume) and the memory volume of the password file.
- Any other cluster: runAsUser and runAsGroup 1883 and fsGroup 1883, as nothing assigns them.
`openshift` ("auto", "true", "false") overrides the detection. Keys of
podSecurityContext win over these defaults.
*/}}
{{- define "mosquitto.podSecurityContext" -}}
{{- $mode := "auto" -}}
{{- if not (kindIs "invalid" .Values.openshift) -}}
{{- $mode = toString .Values.openshift | lower | default "auto" -}}
{{- end -}}
{{- if not (has $mode (list "auto" "true" "false")) -}}
{{- fail (printf "openshift must be auto, true or false, not %q" $mode) -}}
{{- end -}}
{{- $openshift := eq $mode "true" -}}
{{- if eq $mode "auto" -}}
{{- $openshift = .Capabilities.APIVersions.Has "security.openshift.io/v1" -}}
{{- end -}}
{{- $ctx := dict "runAsNonRoot" true "seccompProfile" (dict "type" "RuntimeDefault") -}}
{{- if not $openshift -}}
{{- $_ := set $ctx "runAsUser" 1883 -}}
{{- $_ := set $ctx "runAsGroup" 1883 -}}
{{- $_ := set $ctx "fsGroup" 1883 -}}
{{- end -}}
{{- toYaml (mergeOverwrite $ctx (deepCopy (.Values.podSecurityContext | default dict))) -}}
{{- end -}}
