# `openbao`

Deploy [OpenBao](https://openbao.org/) in high-availability (HA) integrated Raft
mode using the official OCI Helm chart (`oci://ghcr.io/openbao/charts/openbao`).

## Requirements

- **Kubernetes >= 1.30.0** (`kubeVersion: ">= 1.30.0-0"` in chart `0.30.9`).
- **Helm 3** with OCI support and Ansible `kubernetes.core` + `docker-image-py`.
- **3 schedulable nodes** for default HA Raft (the chart sets hard
  `podAntiAffinity` on `kubernetes.io/hostname`; set `server.affinity: ""` and
  `server.ha.replicas: 1` for single-node clusters).
- **Default `StorageClass`** supporting `ReadWriteOnce` PVCs (or override
  `server.dataStorage.storageClass`).

## Role Variables

| Variable | Default | Description |
| --- | --- | --- |
| `openbao_helm_chart_ref` | `oci://ghcr.io/openbao/charts/openbao` | Official OpenBao OCI Helm chart reference. |
| `openbao_helm_chart_version` | `0.30.9` | Pinned Helm chart version (`kubeVersion: ">= 1.30.0-0"`). |
| `openbao_helm_release_namespace` | `openbao` | Kubernetes namespace for the Helm release. |
| `openbao_helm_release_name` | `openbao` | Helm release name. |
| `openbao_helm_kubeconfig` | `"{{ kubeconfig_path \| default('/etc/kubernetes/admin.conf') }}"` | Path to kubeconfig file. |
| `openbao_helm_values` | `{}` | Helm values recursively merged on top of `_openbao_helm_values`. |
| `openbao_image` | `quay.io/openbao/openbao:2.7.4` | Pinned OpenBao server container image. |
| `openbao_snapshot_agent_image` | `ghcr.io/openbao/openbao-snapshot-agent:0.5.0` | Pinned Raft snapshot agent container image. |

The `kubernetes.core.helm` task sets `atomic: false` and `wait: false` because
fresh OpenBao pods remain uninitialized and sealed until init/unseal or
auto-unseal completes. Do **not** set `server.ha.config: ""` in
`openbao_helm_values`—the chart guards ConfigMap rendering on
`server.standalone.config || server.ha.config`.

## Defaults (HA Raft, Internal `ClusterIP`)

`_openbao_helm_values` configures 3-replica HA Raft with `setNodeId: true`,
`auto_join` (`provider=k8s`) instead of static `retry_join` entries (using the
chart's default `serviceAccount.serviceDiscovery` RBAC), `PodDisruptionBudget`,
`updateStrategyType: OnDelete`,
`injector.enabled: false`, `csi.enabled: false`, `snapshotAgent.enabled: false`,
`ClusterIP` Service on port `8200`, `ingress.enabled: false`, and pinned images.

```yaml
- role: atmosphere.common.openbao
  vars:
    openbao_helm_values:
      server:
        nodeSelector:
          openstack-control-plane: enabled
        dataStorage:
          storageClass: general
          size: 20Gi
```

Because `updateStrategyType` defaults to `OnDelete`, upgrade by deleting standby
pods one at a time, running `bao operator step-down` on the leader, then
deleting the former leader pod.

## Examples via `openbao_helm_values`

### TLS (`cert-manager` or Existing Secret)

Create a `kubernetes.io/tls` Secret named `openbao-tls` in the `openbao`
namespace (manually or via a `cert-manager` `Certificate` covering
`openbao`, `openbao.<ns>.svc`, `openbao-active.<ns>.svc`,
`openbao-standby.<ns>.svc`, `*.openbao-internal.<ns>.svc.cluster.local`, and
`localhost`), then enable TLS in `openbao_helm_values`:

Because `auto_join` discovers Pod IPs (not DNS names), TLS deployments using
`auto_join` should set `leader_tls_servername` (and `leader_ca_cert_file`) to
match a DNS SAN on the server certificate, or override `retry_join` with explicit
DNS `leader_api_addr` entries as shown below.

```yaml
openbao_helm_values:
  global:
    tlsDisable: false
  server:
    extraEnvironmentVars:
      BAO_CACERT: /openbao/tls/ca.crt
    volumes:
      - name: openbao-tls
        secret:
          secretName: openbao-tls
          defaultMode: 420
    volumeMounts:
      - name: openbao-tls
        mountPath: /openbao/tls
        readOnly: true
    ha:
      raft:
        config: |
          ui = true

          listener "tcp" {
            tls_disable = 0
            address = "[::]:8200"
            cluster_address = "[::]:8201"
            tls_cert_file = "/openbao/tls/tls.crt"
            tls_key_file = "/openbao/tls/tls.key"
          }

          storage "raft" {
            path = "/openbao/data"
            retry_join {
              leader_api_addr = "https://openbao-0.openbao-internal:8200"
              leader_ca_cert_file = "/openbao/tls/ca.crt"
            }
            retry_join {
              leader_api_addr = "https://openbao-1.openbao-internal:8200"
              leader_ca_cert_file = "/openbao/tls/ca.crt"
            }
            retry_join {
              leader_api_addr = "https://openbao-2.openbao-internal:8200"
              leader_ca_cert_file = "/openbao/tls/ca.crt"
            }
          }

          service_registration "kubernetes" {}
```

### Auto-Unseal (`seal` HCL + `extraSecretEnvironmentVars`)

Pass credentials through Kubernetes Secrets using `extraSecretEnvironmentVars`
(never place plaintext credentials in `server.ha.raft.config`, which is stored
in a ConfigMap). When combining with TLS, merge the `listener` and `retry_join`
TLS settings above into `server.ha.raft.config`.

```yaml
openbao_helm_values:
  server:
    extraSecretEnvironmentVars:
      - envName: AWS_ACCESS_KEY_ID
        secretName: openbao-awskms-creds
        secretKey: AWS_ACCESS_KEY_ID
      - envName: AWS_SECRET_ACCESS_KEY
        secretName: openbao-awskms-creds
        secretKey: AWS_SECRET_ACCESS_KEY
    ha:
      raft:
        config: |
          ui = true

          listener "tcp" {
            tls_disable = 1
            address = "[::]:8200"
            cluster_address = "[::]:8201"
          }

          storage "raft" {
            path = "/openbao/data"
            retry_join {
              leader_api_addr = "http://openbao-0.openbao-internal:8200"
            }
            retry_join {
              leader_api_addr = "http://openbao-1.openbao-internal:8200"
            }
            retry_join {
              leader_api_addr = "http://openbao-2.openbao-internal:8200"
            }
          }

          seal "awskms" {
            region     = "us-east-1"
            kms_key_id = "alias/openbao-autounseal"
          }

          service_registration "kubernetes" {}
```

Without a `seal` block, initialize `openbao-0` with Shamir keys
(`kubectl -n openbao exec openbao-0 -- bao operator init`) and unseal each pod.

### Off-Cluster Raft Snapshots (`snapshotAgent`)

> **WARNING:** Store Raft snapshots in an **off-cluster** S3 target. Do **not**
> depend solely on the same Ceph RGW instance whose SSE-S3 encryption keys are
> managed by this OpenBao cluster—losing OpenBao would prevent decrypting its
> own recovery snapshots.

Pre-create the S3 credentials Secret in the `openbao` namespace with
`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, and configure the Kubernetes
auth role (`baoRole`) with `read` access to `sys/storage/raft/snapshot`.

```yaml
openbao_helm_values:
  snapshotAgent:
    enabled: true
    schedule: "*/15 * * * *"
    s3CredentialsSecret: openbao-snapshot-s3
    config:
      s3Host: s3.us-east-1.amazonaws.com
      s3Bucket: prod-openbao-snapshots
      s3Uri: s3://prod-openbao-snapshots
      s3ExpireDays: "30"
      baoAuthPath: kubernetes
      baoRole: snapshot
    # When internal TLS is enabled, mount ca.crt and set BAO_CACERT:
    extraVolumes:
      - name: openbao-tls
        secret:
          secretName: openbao-tls
          defaultMode: 420
    extraVolumeMounts:
      - name: openbao-tls
        mountPath: /openbao/tls/ca.crt
        subPath: ca.crt
        readOnly: true
    extraEnvironmentVars:
      BAO_CACERT: /openbao/tls/ca.crt
```
