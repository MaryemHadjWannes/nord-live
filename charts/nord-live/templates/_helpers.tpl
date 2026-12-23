{{- define "nord-live.image" -}}
{{ .root.Values.image.registry }}/nord-live-{{ .name }}:{{ .root.Values.image.tag }}
{{- end -}}

{{- define "nord-live.labels" -}}
app.kubernetes.io/name: {{ .name }}
app.kubernetes.io/part-of: nord-live
{{- end -}}

{{- define "nord-live.dbenv" -}}
- name: POSTGRES_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ .Values.database.secretName }}
      key: POSTGRES_PASSWORD
- name: DATABASE_URL
  value: postgresql://nordlive:$(POSTGRES_PASSWORD)@{{ .Values.database.host }}:{{ .Values.database.port }}/nordlive
{{- end -}}
