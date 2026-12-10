# CKA カリキュラム v1.37 と理論書の対応

出典：CNCF「Certified Kubernetes Administrator (CKA) Exam Curriculum」v1.37（CC BY 4.0）。
項目は原文（英語）の順。「カード」列は、その項目を問うカードの ID（Z＝穴埋め、S＝択一）。

| 分野（配点） | カリキュラムの項目（原文） | 理論書の節 | カード |
| --- | --- | --- | --- |
| ストレージ（10%） | Implement storage classes and dynamic volume provisioning | 07 章 5・6 | Z-STO-004〜007、S-STO-005・006・008・012 |
| ストレージ（10%） | Configure volume types, access modes and reclaim policies | 07 章 1・3・4 | Z-STO-001・002・003・008・009、S-STO-001・002・003・009・013 |
| ストレージ（10%） | Manage persistent volumes and persistent volume claims | 07 章 2・7・9 | Z-STO-010〜012、S-STO-004・007・010・011 |
| トラブルシューティング（30%） | Troubleshoot clusters and nodes | 08 章 1・2・6 | Z-TRB-001〜009・011〜013・026・036〜038、S-TRB-001・002・005〜007・010〜013・023・033・034 |
| トラブルシューティング（30%） | Troubleshoot cluster components | 08 章 3・4 | Z-TRB-032・033・035、S-TRB-003・004・008・009 |
| トラブルシューティング（30%） | Monitor cluster and application resource usage | 08 章 7 | Z-TRB-021〜025、S-TRB-014〜018 |
| トラブルシューティング（30%） | Manage and evaluate container output streams | 08 章 5、09 章 1 | Z-TRB-014〜020・027〜029・034、S-TRB-035・036 |
| トラブルシューティング（30%） | Troubleshoot services and networking | 09 章 4〜7、05 章 7.1 | Z-NET-013〜015、S-NET-013・015・022、S-TRB-024〜032 |
| ワークロードとスケジューリング（15%） | Understand application deployments and how to perform rolling update and rollbacks | 03 章 2・2.1 | Z-WLD-001〜006、Z-TRB-030・031、S-WLD-001・002 |
| ワークロードとスケジューリング（15%） | Use ConfigMaps and Secrets to configure applications | 03 章 5 | Z-WLD-010・020・021、Z-TRB-010、S-WLD-020〜022 |
| ワークロードとスケジューリング（15%） | Configure workload autoscaling | 03 章 6 | Z-WLD-011・012、S-WLD-007・008 |
| ワークロードとスケジューリング（15%） | Understand the primitives used to create robust, self-healing, application deployments | 03 章 2・3・4・7・8 | Z-WLD-007〜009・013・014、S-WLD-003〜005・009〜011、S-TRB-019〜022・033 |
| ワークロードとスケジューリング（15%） | Configure Pod admission and scheduling (limits, node affinity, etc.) | 04 章 全体（特に 2〜8・10） | Z-WLD-015〜019、S-WLD-006・012〜019 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Manage role based access control (RBAC) | 02 章 1〜4 | Z-CLU-022〜028、S-CLU-018〜023 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Prepare underlying infrastructure for installing a Kubernetes cluster | 01 章 2・3 | Z-CLU-020・021、S-CLU-016・017 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Create and manage Kubernetes clusters using kubeadm | 01 章 4・5・9 | Z-CLU-001〜006、S-CLU-013〜015 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Manage the lifecycle of Kubernetes clusters | 01 章 6・7・8・10 | Z-CLU-007〜017、S-CLU-001〜009 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Implement and configure a highly-available control plane | 01 章 11 | Z-CLU-018・019、S-CLU-010・012 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Use Helm and Kustomize to install cluster components | 02 章 5・6 | Z-CLU-029〜031、S-CLU-011・024〜027 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Understand extension interfaces (CNI, CSI, CRI, etc.) | 02 章 7、07 章 6 | S-CLU-016・029、S-TRB-013、Z-TRB-037・038 |
| クラスターのアーキテクチャ・インストール・設定（25%） | Understand CRDs, install and configure operators | 02 章 8 | Z-CLU-032、S-CLU-028・030 |
| サービスとネットワーク（20%） | Understand connectivity between Pods | 05 章 1 | S-NET-001・008 |
| サービスとネットワーク（20%） | Define and enforce Network Policies | 06 章 6 | Z-NET-021・022、S-NET-021〜027 |
| サービスとネットワーク（20%） | Use ClusterIP, NodePort, LoadBalancer service types and endpoints | 05 章 2〜5 | Z-NET-001〜007、S-NET-002・004〜007 |
| サービスとネットワーク（20%） | Use the Gateway API to manage Ingress traffic | 06 章 3・4 | Z-NET-009・010・017〜020、S-NET-018〜020 |
| サービスとネットワーク（20%） | Know how to use Ingress controllers and Ingress resources | 06 章 1・2 | Z-NET-016・023、S-NET-015〜017 |
| サービスとネットワーク（20%） | Understand and use CoreDNS | 05 章 6・7 | Z-NET-008・011〜015、S-NET-009〜014 |

原文の分野名「Servicing and Networking」は、公式の誤植（Services）。配点は 10 + 30 + 15 + 25 + 20 = 100。
