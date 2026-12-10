# CKAD カリキュラム v1.37 と理論書の対応

出典：CNCF「Certified Kubernetes Application Developer (CKAD) Exam Curriculum」v1.37（CC BY 4.0）。
項目は原文（英語）の順で 5 分野 24 項目。「カード」列は、その項目を問うカードの ID（Z＝穴埋め、S＝択一）で、カードを書く段階で埋める。
原文の「Kustomize」は「Application Deployment」の枠に独立した行として載っている。

| 分野（配点） | カリキュラムの項目（原文） | 理論書の節 | カード |
| --- | --- | --- | --- |
| アプリケーションの設計とビルド（20%） | Define, build and modify container images | 01 章 1〜8・10 | |
| アプリケーションの設計とビルド（20%） | Choose and use the right workload resource (Deployment, DaemonSet, CronJob, etc.) | 02 章 1〜3 | |
| アプリケーションの設計とビルド（20%） | Understand multi-container Pod design patterns (e.g. sidecar, init and others) | 02 章 4 | |
| アプリケーションの設計とビルド（20%） | Utilize persistent and ephemeral volumes | 02 章 5〜7 | |
| アプリケーションのデプロイ（20%） | Use Kubernetes primitives to implement common deployment strategies (e.g. blue/green or canary) | 03 章 1・5〜7 | |
| アプリケーションのデプロイ（20%） | Understand Deployments and how to perform rolling updates | 03 章 2〜4 | |
| アプリケーションのデプロイ（20%） | Use the Helm package manager to deploy existing packages | 04 章 1〜3 | |
| アプリケーションのデプロイ（20%） | Kustomize | 04 章 4〜5 | |
| アプリケーションの観測と保守（15%） | Understand API deprecations（原文の綴りは depreciations） | 05 章 1 | |
| アプリケーションの観測と保守（15%） | Implement probes and health checks | 05 章 2 | |
| アプリケーションの観測と保守（15%） | Use built-in CLI tools to monitor Kubernetes applications | 05 章 3 | |
| アプリケーションの観測と保守（15%） | Utilize container logs | 05 章 4 | |
| アプリケーションの観測と保守（15%） | Debugging in Kubernetes | 06 章 全体 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Discover and use resources that extend Kubernetes (CRD, Operators) | 09 章 5・6 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand authentication, authorization and admission control | 09 章 1〜3 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand requests, limits, quotas | 07 章 2〜5 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Define resource requirements | 07 章 1 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand ConfigMaps | 08 章 1・2・5 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Create & consume Secrets | 08 章 3・4 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand ServiceAccounts | 09 章 4 | |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand Application Security (SecurityContexts, Capabilities, etc.) | 10 章 全体 | |
| サービスとネットワーク（20%） | Demonstrate basic understanding of NetworkPolicies | 12 章 全体 | |
| サービスとネットワーク（20%） | Provide and troubleshoot access to applications via services | 11 章 1〜5 | |
| サービスとネットワーク（20%） | Use Ingress rules to expose applications | 11 章 6・7 | |

配点は 20 + 20 + 15 + 25 + 20 = 100。分野名は日本語に訳してあり、原文は Application Design and Build / Application Deployment / Application Observability and Maintenance / Application Environment, Configuration and Security / Services and Networking。
