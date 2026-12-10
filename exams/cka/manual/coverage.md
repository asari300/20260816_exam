# CKA カリキュラム v1.37 と理論書の対応

出典：CNCF「Certified Kubernetes Administrator (CKA) Exam Curriculum」v1.37（CC BY 4.0）。
項目は原文（英語）の順。「カード」列は、カード作成のあとで ID を入れる（今は空）。

| 分野（配点） | カリキュラムの項目（原文） | 理論書の節 | カード |
| --- | --- | --- | --- |
| ストレージ（10%） | Implement storage classes and dynamic volume provisioning | 07 章 5・6 | |
| ストレージ（10%） | Configure volume types, access modes and reclaim policies | 07 章 1・3・4 | |
| ストレージ（10%） | Manage persistent volumes and persistent volume claims | 07 章 2・7・9 | |
| トラブルシューティング（30%） | Troubleshoot clusters and nodes | 08 章 1・2・6 | |
| トラブルシューティング（30%） | Troubleshoot cluster components | 08 章 3・4 | |
| トラブルシューティング（30%） | Monitor cluster and application resource usage | 08 章 7 | |
| トラブルシューティング（30%） | Manage and evaluate container output streams | 08 章 5、09 章 1 | |
| トラブルシューティング（30%） | Troubleshoot services and networking | 09 章 4〜7、05 章 7.1 | |
| ワークロードとスケジューリング（15%） | Understand application deployments and how to perform rolling update and rollbacks | 03 章 2・2.1 | |
| ワークロードとスケジューリング（15%） | Use ConfigMaps and Secrets to configure applications | 03 章 5 | |
| ワークロードとスケジューリング（15%） | Configure workload autoscaling | 03 章 6 | |
| ワークロードとスケジューリング（15%） | Understand the primitives used to create robust, self-healing, application deployments | 03 章 2・3・4・7・8 | |
| ワークロードとスケジューリング（15%） | Configure Pod admission and scheduling (limits, node affinity, etc.) | 04 章 全体（特に 2〜8・10） | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Manage role based access control (RBAC) | 02 章 1〜4 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Prepare underlying infrastructure for installing a Kubernetes cluster | 01 章 2・3 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Create and manage Kubernetes clusters using kubeadm | 01 章 4・5・9 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Manage the lifecycle of Kubernetes clusters | 01 章 6・7・8・10 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Implement and configure a highly-available control plane | 01 章 11 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Use Helm and Kustomize to install cluster components | 02 章 5・6 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Understand extension interfaces (CNI, CSI, CRI, etc.) | 02 章 7、07 章 6 | |
| クラスターのアーキテクチャ・インストール・設定（25%） | Understand CRDs, install and configure operators | 02 章 8 | |
| サービスとネットワーク（20%） | Understand connectivity between Pods | 05 章 1 | |
| サービスとネットワーク（20%） | Define and enforce Network Policies | 06 章 6 | |
| サービスとネットワーク（20%） | Use ClusterIP, NodePort, LoadBalancer service types and endpoints | 05 章 2〜5 | |
| サービスとネットワーク（20%） | Use the Gateway API to manage Ingress traffic | 06 章 3・4 | |
| サービスとネットワーク（20%） | Know how to use Ingress controllers and Ingress resources | 06 章 1・2 | |
| サービスとネットワーク（20%） | Understand and use CoreDNS | 05 章 6・7 | |

原文の分野名「Servicing and Networking」は、公式の誤植（Services）。配点は 10 + 30 + 15 + 25 + 20 = 100。
