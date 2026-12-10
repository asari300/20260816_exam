# CKAD カリキュラム v1.37 と理論書の対応

出典：CNCF「Certified Kubernetes Application Developer (CKAD) Exam Curriculum」v1.37（CC BY 4.0）。
項目は原文（英語）の順で 5 分野 24 項目。「カード」列は、その項目を問うカードの ID（Z＝穴埋め、S＝択一）で、カードを書く段階で埋める。
原文の「Kustomize」は「Application Deployment」の枠に独立した行として載っている。

| 分野（配点） | カリキュラムの項目（原文） | 理論書の節 | カード |
| --- | --- | --- | --- |
| アプリケーションの設計とビルド（20%） | Define, build and modify container images | 01 章 1〜8・10 | Z-DES-001, Z-DES-002, Z-DES-003, Z-DES-004, Z-DES-005, Z-DES-006, Z-DES-007, Z-DES-008, Z-DES-009, Z-DES-022, S-DES-001, S-DES-002, S-DES-003, S-DES-004, S-DES-005, S-DES-006, S-DES-007, S-DES-008, S-DES-009, S-DES-010 |
| アプリケーションの設計とビルド（20%） | Choose and use the right workload resource (Deployment, DaemonSet, CronJob, etc.) | 02 章 1〜3 | Z-DES-010, Z-DES-011, Z-DES-012, Z-DES-013, Z-DES-014, Z-DES-015, Z-DES-016, S-DES-011, S-DES-012, S-DES-013, S-DES-014, S-DES-015 |
| アプリケーションの設計とビルド（20%） | Understand multi-container Pod design patterns (e.g. sidecar, init and others) | 02 章 4 | Z-DES-017, Z-DES-018, S-DES-016, S-DES-017, S-DES-018 |
| アプリケーションの設計とビルド（20%） | Utilize persistent and ephemeral volumes | 02 章 5〜7 | Z-DES-019, Z-DES-020, Z-DES-021, S-DES-019, S-DES-020, S-DES-021, S-DES-022 |
| アプリケーションのデプロイ（20%） | Use Kubernetes primitives to implement common deployment strategies (e.g. blue/green or canary) | 03 章 1・5〜7 | Z-DEP-007, S-DEP-006, S-DEP-007, S-DEP-008, S-DEP-021 |
| アプリケーションのデプロイ（20%） | Understand Deployments and how to perform rolling updates | 03 章 2〜4 | Z-DEP-001, Z-DEP-002, Z-DEP-003, Z-DEP-004, Z-DEP-005, Z-DEP-006, Z-DEP-008, S-DEP-001, S-DEP-002, S-DEP-003, S-DEP-004, S-DEP-005 |
| アプリケーションのデプロイ（20%） | Use the Helm package manager to deploy existing packages | 04 章 1〜3 | Z-DEP-009, Z-DEP-010, Z-DEP-011, Z-DEP-012, Z-DEP-013, Z-DEP-014, Z-DEP-015, Z-DEP-016, S-DEP-009, S-DEP-010, S-DEP-011, S-DEP-012, S-DEP-013, S-DEP-014, S-DEP-015, S-DEP-022 |
| アプリケーションのデプロイ（20%） | Kustomize | 04 章 4〜5 | Z-DEP-017, Z-DEP-018, Z-DEP-019, Z-DEP-020, Z-DEP-021, Z-DEP-022, S-DEP-016, S-DEP-017, S-DEP-018, S-DEP-019, S-DEP-020 |
| アプリケーションの観測と保守（15%） | Understand API deprecations（原文の綴りは depreciations） | 05 章 1 | Z-OBS-001, Z-OBS-002, Z-OBS-003, Z-OBS-004, S-OBS-001, S-OBS-002, S-OBS-003, S-OBS-004 |
| アプリケーションの観測と保守（15%） | Implement probes and health checks | 05 章 2 | Z-OBS-005, Z-OBS-006, Z-OBS-007, Z-OBS-008, Z-OBS-009, S-OBS-005, S-OBS-006, S-OBS-007, S-OBS-008 |
| アプリケーションの観測と保守（15%） | Use built-in CLI tools to monitor Kubernetes applications | 05 章 3 | Z-OBS-010, Z-OBS-011, Z-OBS-012, S-OBS-009, S-OBS-010 |
| アプリケーションの観測と保守（15%） | Utilize container logs | 05 章 4 | Z-OBS-013, Z-OBS-014, Z-OBS-015, Z-OBS-016, S-OBS-011, S-OBS-012, S-OBS-014 |
| アプリケーションの観測と保守（15%） | Debugging in Kubernetes | 06 章 全体 | Z-OBS-017, S-OBS-013, S-OBS-015, S-OBS-016, S-OBS-017 |
| アプリケーションの環境・構成・セキュリティ（25%） | Discover and use resources that extend Kubernetes (CRD, Operators) | 09 章 5・6 | Z-ENV-015, Z-ENV-016, Z-ENV-017, S-ENV-014, S-ENV-015, S-ENV-016 |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand authentication, authorization and admission control | 09 章 1〜3 | Z-ENV-018, Z-ENV-021, S-ENV-017, S-ENV-021 |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand requests, limits, quotas | 07 章 2〜5 | Z-ENV-002, Z-ENV-003, Z-ENV-005, Z-ENV-006, S-ENV-001, S-ENV-002, S-ENV-003, S-ENV-005 |
| アプリケーションの環境・構成・セキュリティ（25%） | Define resource requirements | 07 章 1 | Z-ENV-001, Z-ENV-004, S-ENV-004 |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand ConfigMaps | 08 章 1・2・5 | Z-ENV-007, Z-ENV-008, Z-ENV-009, Z-ENV-013, Z-ENV-014, S-ENV-006, S-ENV-007, S-ENV-011, S-ENV-012, S-ENV-013 |
| アプリケーションの環境・構成・セキュリティ（25%） | Create & consume Secrets | 08 章 3・4 | Z-ENV-010, Z-ENV-011, Z-ENV-012, S-ENV-008, S-ENV-009, S-ENV-010 |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand ServiceAccounts | 09 章 4 | Z-ENV-019, Z-ENV-020, S-ENV-018, S-ENV-019, S-ENV-020 |
| アプリケーションの環境・構成・セキュリティ（25%） | Understand Application Security (SecurityContexts, Capabilities, etc.) | 10 章 全体 | Z-ENV-022, Z-ENV-023, Z-ENV-024, Z-ENV-025, Z-ENV-026, Z-ENV-027, S-ENV-022, S-ENV-023, S-ENV-024, S-ENV-025, S-ENV-026, S-ENV-027 |
| サービスとネットワーク（20%） | Demonstrate basic understanding of NetworkPolicies | 12 章 全体 | Z-NET-018, Z-NET-019, Z-NET-020, Z-NET-021, Z-NET-022, S-NET-013, S-NET-014, S-NET-015, S-NET-016, S-NET-017, S-NET-018, S-NET-019, S-NET-020 |
| サービスとネットワーク（20%） | Provide and troubleshoot access to applications via services | 11 章 1〜5 | Z-NET-001, Z-NET-002, Z-NET-003, Z-NET-004, Z-NET-005, Z-NET-006, Z-NET-007, Z-NET-008, Z-NET-009, S-NET-001, S-NET-002, S-NET-003, S-NET-004, S-NET-005, S-NET-006, S-NET-007, S-NET-021, S-NET-022 |
| サービスとネットワーク（20%） | Use Ingress rules to expose applications | 11 章 6・7 | Z-NET-010, Z-NET-011, Z-NET-012, Z-NET-013, Z-NET-014, Z-NET-015, Z-NET-016, Z-NET-017, S-NET-008, S-NET-009, S-NET-010, S-NET-011, S-NET-012 |

配点は 20 + 20 + 15 + 25 + 20 = 100。分野名は日本語に訳してあり、原文は Application Design and Build / Application Deployment / Application Observability and Maintenance / Application Environment, Configuration and Security / Services and Networking。
