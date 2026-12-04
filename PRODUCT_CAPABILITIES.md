# NetConfig 完整功能覆蓋與開發清單

更新：2026-12-04。由 PRODUCT_CAPABILITIES.json 產生。

原始 1–10 全部，加上網路、流量、設定、IPAM 與平台能力；是正式開發範圍，不限最近三項。

**這是已批准的完整開發範圍與現況清單，不是宣稱 160 項都已完成。**

對照目標是 PRTG 的監控流程，以及 SolarWinds NPM／NTA／NCM、相關 SAM／虛擬化／IPAM／UDT 能力。各產品與版本並非單一相同功能包；正式文件用來核對範圍，本表的驗收條件由 NetConfig 需求制定。

已有來源功能不否認使用者多年現場使用；來源能力、實機測試及完整產品驗收是不同事實。

新增選配模組預設 Off，保留既有設定；core 正確性修正不提供保留錯誤的開關。

尚未實作的開關只是開發規劃，不新增空殼 checkbox；目前三個新增選配開關保持原狀。

## 現況分布

數量不是成熟度或追平百分比；一個來源功能也可能仍缺廠牌、規模或實機驗收。

| 狀態 | 項目數 | 定義 |
| --- | ---: | --- |
| 已有來源功能 | 15 | 已有來源功能，不等於全廠牌或實機資格驗證完成 |
| 部分實作 | 85 | 已有部分能力或基礎，本列完整驗收尚未達成 |
| 待實作 | 58 | 待實作，不是已提供功能 |
| 待核對 | 2 | 須重新核對來源，未認定完成 |

## 分段交付

下一個執行段：PARITY-01，先完成共用 Sensor／Channel 與真正 ICMP Ping。現有資料庫增長、介面噪音、路由過期和 UI 缺陷也在清單中，不能用新增功能取代修正。

| 分段 | 可操作結果 | 範圍 |
| --- | --- | --- |
| PARITY-01 | Sensor／Channel 與 ICMP Ping | SEN, ADP |
| PARITY-02 | 依賴、低噪介面告警與現有拓撲缺陷 | DEP, NET |
| PARITY-03 | 繼承、發現與完整範本 | HIE, DSC |
| PARITY-04 | 可用率、SLA、暫停與維護 | SLA, PAU |
| PARITY-05 | 通知政策、升級、值班與送達 | NTF |
| PARITY-06 | DNS／NTP／SQL／HTTP／Windows／Linux | ADP |
| PARITY-07 | 完整分站與 HA 實機驗證 | SITE |
| PARITY-08 | NOC、地圖與實測路徑 | NOC, NET |
| PARITY-09 | 流量品質、IPAM 與設定生命週期 | FLW, INV, CFG |
| PARITY-10 | 虛擬化、雲端、硬體與監控目錄 | ADP |
| PARITY-GATE | 每批平台可靠性與整體功能覆蓋驗收 | SEN, DEP, HIE, DSC, SLA, SITE, PAU, NOC, NTF, ADP, NET, FLW, CFG, INV, OPS |

## 共通完成條件

1. 設定、收集、正規化、狀態、持久化、查詢、Web/API、權限、關閉及回歸測試均要接通。
2. 高基數資料先定量、速率、空間與清理預算，保留七天明細及三十天每日彙總。
3. 按鈕、JSON 入口或假資料展示不足以標完成；計畫開關不能冒充已有功能。
4. 實際執行必需的廠牌與環境測試後才登記 live PASS，使用經驗與資格標籤分開。
5. 外部 DB 容錯、負載平衡及 SIEM 必須有整合／部署驗收，不能列成已內建。
6. 修改不能只修表面，底層與 API、Web、通知結果必須同步。

## 每項功能與驗收條件

### SEN · Sensor／Channel 共用模型

原始清單第 1 項 · P0 · 啟用方式／規劃：core

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| SEN-01 | 穩定 Sensor 身份 | 部分實作 | 重啟、重新命名及升級後仍可追溯同一監控，不產生重複採樣。 |
| SEN-02 | 單一 Sensor 多 Channel | 待實作 | Ping 的延遲、最小、最大、丟包及抖動共用同一 Sensor。 |
| SEN-03 | 主 Channel | 待實作 | 卡片、清單、API 及通知使用同一選定主值。 |
| SEN-04 | 數值、布林、文字對照與單位 | 部分實作 | 缺值與未知不能當成 0 或正常，狀態與單位一致。 |
| SEN-05 | 縮放、計數器差值與速率 | 部分實作 | 處理 counter wrap、設備重啟及不規則間隔。 |
| SEN-06 | 每 Channel 上下限、遲滯與持續時間 | 待實作 | 各通道可分別觸發 Warning/Critical 並定義恢復條件。 |
| SEN-07 | 多 CPU／磁碟／VPN 分組心跳圖 | 部分實作 | 同類項目合併小圖，滑鼠和鍵盤都能查時間與通道值。 |
| SEN-08 | 每輪寫入預算與批次保存 | 部分實作 | 按本次收集目標更新，不按全庫設備數重複改寫。 |
| SEN-09 | 舊資料與身份遷移 | 待實作 | 可重入、保留既有歷史和告警身份，無聲資料遺失不算成功。 |
| SEN-10 | 共用 Adapter 結果契約 | 待實作 | 新增協定不再另造一套歷史、狀態、通知和圖表。 |

已核對的來源入口：[sensor.py](opt/netconfig/netconfig/sensor.py)、[vendor_measurements.py](opt/netconfig/netconfig/vendor_measurements.py)、[web_history.py](opt/netconfig/netconfig/web_history.py)。

### DEP · 依賴暫停及介面告警降噪

原始清單第 2 項 · P0 · 啟用方式／規劃：optional_dependency_pause

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| DEP-01 | 設定主 Sensor 及下游依賴 | 部分實作 | 使用者明確指定主監控，能查誰依賴誰。 |
| DEP-02 | 上游故障時暫停／抑制子監控 | 部分實作 | 保留證據與原因，避免一個上游故障發出整批重複告警。 |
| DEP-03 | Unknown、過期與手動暫停分開 | 待實作 | 沒有採樣或主監控被手動暫停，不得推定上游 Down。 |
| DEP-04 | 循環、深度及範圍保護 | 部分實作 | 拒絕自循環，跨站及遍歷有界。 |
| DEP-05 | 多主監控 AND／OR 規則 | 待實作 | 多上游的條件有明確設定，不用同時故障猜因果。 |
| DEP-06 | 上游恢復後延遲重查 | 待實作 | 恢復等待期內不重發全部告警。 |
| DEP-07 | 介面預設收集而非全面告警 | 部分實作 | 一般電腦開關不會預設觸發營運警報。 |
| DEP-08 | 人工選定基礎設施告警介面 | 待實作 | WAN、LAG、LLDP/CDP 等可提建議，但不自行採納。 |
| DEP-09 | Poll 與 Trap 共用介面政策 | 部分實作 | 同一介面的抑制、嚴重性及恢復條件一致。 |
| DEP-10 | Down／Up 確認及 flap 彙總 | 部分實作 | 連續失敗和恢復可設定，反覆震盪能彙成一件事件。 |
| DEP-11 | errors／discards 使用差值或速率 | 部分實作 | 歷史累計值非零不能永久告警，首次採樣缺前值應顯示未知。 |

已核對的來源入口：[dependencies.py](opt/netconfig/netconfig/dependencies.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[operational_events.py](opt/netconfig/netconfig/operational_events.py)、[sensor.py](opt/netconfig/netconfig/sensor.py)。

### HIE · Site／Group／Device／Sensor 繼承

原始清單第 3 項 · P1 · 啟用方式／規劃：optional_policy_inheritance

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| HIE-01 | 站點與巢狀群組樹 | 部分實作 | 按 Site/Group 管理，不因多重分類重複輪詢同設備。 |
| HIE-02 | 各層掃描間隔 | 待實作 | 可覆寫且可查有效值來自哪一層。 |
| HIE-03 | 憑證參照繼承 | 部分實作 | 只繼承 vault 參照，不散播明文。 |
| HIE-04 | 通知與值班繼承 | 待實作 | 收件人、停用及子層覆寫來源可查。 |
| HIE-05 | 維護與依賴繼承 | 待實作 | 合併規則明確，不靜默取消限制。 |
| HIE-06 | Channel 限值及單位繼承 | 待實作 | 不同類型不得誤用單位及門檻。 |
| HIE-07 | 標籤、模板與監控組合 | 部分實作 | 快照新增與持續繼承分開呈現。 |
| HIE-08 | 批次預覽、衝突及回復 | 部分實作 | 一百台變更先看影響數與差異，不能改未選欄位。 |

已核對的來源入口：[config.py](opt/netconfig/netconfig/config.py)、[device_templates.py](opt/netconfig/netconfig/device_templates.py)、[inventory.py](opt/netconfig/netconfig/inventory.py)。

### DSC · 受控發現與設備範本

原始清單第 4 項 · P1 · 啟用方式／規劃：optional_discovery_enrollment

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| DSC-01 | 核准 IP／CIDR 發現範圍 | 待核對 | 限制主機數、速率、並行數與排除網段，不自行擴大掃描。 |
| DSC-02 | Ping／ARP／SNMP 辨識 | 部分實作 | ICMP 被擋不等於設備不存在，身份需來源證據。 |
| DSC-03 | sysObjectID／Vendor Profile 配對 | 部分實作 | 預覽廠牌與建議監控，未知不猜測。 |
| DSC-04 | 名稱、IP、MAC、序號去重 | 部分實作 | 同設備多個位址可人工合併，避免重複負載。 |
| DSC-05 | 發現後審查再納管 | 部分實作 | 未確認設備不能自行長期輪詢。 |
| DSC-06 | 設定快照範本批次新增（optional_device_templates） | 已有來源功能 | 現有範本預覽後 create-only 加入，不覆蓋舊設備。 |
| DSC-07 | Router／Switch／Firewall 範本包 | 部分實作 | CPU、Memory、介面、VPN、硬體與告警介面可選。 |
| DSC-08 | Linux／Windows／Application 範本包 | 部分實作 | 按能力選資源、服務和網址，分類欄位不串用。 |
| DSC-09 | 憑證與權限預先測試 | 部分實作 | 測試未儲存值，區分認證、權限、協定與不支援。 |
| DSC-10 | 定期發現與待審清單 | 待實作 | 重掃不重複建立，新出現和消失設備有待辦。 |

已核對的來源入口：[device_templates.py](opt/netconfig/netconfig/device_templates.py)、[manager.py](opt/netconfig/netconfig/manager.py)、[web_optional.py](opt/netconfig/netconfig/web_optional.py)、[web_ux.py](opt/netconfig/netconfig/web_ux.py)。

### SLA · 可用率、歷史與 SLA

原始清單第 5 項 · P1 · 啟用方式／規劃：optional_availability_reports

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| SLA-01 | Up／Down／Unknown／Paused 時間模型 | 部分實作 | 按時間計算，沒有資料不能補成 Up。 |
| SLA-02 | 可用率與 Coverage | 待實作 | 分子、分母、未知及有效覆蓋明確呈現。 |
| SLA-03 | 停機起訖、時間與清單 | 部分實作 | 跨重啟和報表邊界仍可追蹤，標示不完整事件。 |
| SLA-04 | MTTR／MTBF | 待實作 | 依明確故障定義計算，維護和缺值不能混入。 |
| SLA-05 | 維護與依賴時間排除 | 待實作 | 報表列出排除時間，政策修改不靜默改寫舊結果。 |
| SLA-06 | 七天明細、第三十天內每日彙總 | 已有來源功能 | 保留現有 7/30 天政策，彙總有筆數及缺口。 |
| SLA-07 | 時間加權每日 SLA | 待實作 | 壓縮前保存各狀態秒數，不能用日均值冒充精確可用率。 |
| SLA-08 | 站點、群組、業務服務 SLA | 待實作 | 可定目標及工作時段，下鑽造成違約的監控。 |
| SLA-09 | 排程 HTML／CSV／PDF 報表 | 部分實作 | 期間超過保留範圍時標不完整，不私自延長保存。 |

已核對的來源入口：[history_policy.py](opt/netconfig/netconfig/history_policy.py)、[history_rollup.py](opt/netconfig/netconfig/history_rollup.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[sensor.py](opt/netconfig/netconfig/sensor.py)。

### SITE · 完整分站 Collector 與 HA

原始清單第 6 項 · P1 · 啟用方式／規劃：optional_site_collectors

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| SITE-01 | 分站向外配對、認證與撤銷 | 已有來源功能 | HTTPS、站點 token 範圍、單一安裝身份與世代切換已接通。 |
| SITE-02 | 遠端 TCP／UDP／HTTP／TLS | 已有來源功能 | 中央不重複檢查，保留原時間並回到同一歷史。 |
| SITE-03 | 遠端 ICMP 與 Channel | 待實作 | 使用和中央相同契約，不以 TCP 成功假裝 ICMP。 |
| SITE-04 | 遠端 SNMP／Vendor／介面／鄰居 | 待實作 | 隔離子網可收集，憑證限站點與設備範圍。 |
| SITE-05 | 遠端唯讀 SSH 設定及路由 | 待實作 | 固定允許命令，不變成任意遠端 shell。 |
| SITE-06 | 有界暫存、重送及去重 | 已有來源功能 | 已有 100 MiB/10,000 結果上限和有序確認。 |
| SITE-07 | 長時間離線收集授權 | 部分實作 | 目前 120 秒到期會停，完整探針需可設定、可撤銷離線政策。 |
| SITE-08 | 分站本地健康、告警及狀態頁 | 待實作 | 中央失聯仍可看狀態，恢復後不重複通知。 |
| SITE-09 | 時鐘、容量、延遲與遺失判定 | 部分實作 | 區分設備故障、站點失聯、緩存滿、時鐘與拒收。 |
| SITE-10 | Collector 轉移與故障接管 | 部分實作 | 撤銷舊擁有權後轉派，不重複收集或告警。 |
| SITE-11 | PostgreSQL 排程接管（optional_high_availability） | 部分實作 | 已有程式與本機測試，多主機、分割及共享儲存故障尚須實測。 |
| SITE-12 | Web、Session 與憑證容錯（optional_high_availability） | 部分實作 | 入口、同步及重登入行為完整列出，不能只靠排程鎖宣稱完整 HA。 |
| SITE-13 | 資料庫容錯與災難恢復（optional_high_availability） | 部分實作 | 外部 PostgreSQL 容錯需受支援部署、健康檢查、還原及實機演練。 |
| SITE-14 | Agent 相容、升級及退役 | 待實作 | 識別版本、拒絕不相容資料，明確處理未送結果。 |

已核對的來源入口：[ha.py](opt/netconfig/netconfig/ha.py)、[ha_runtime.py](opt/netconfig/netconfig/ha_runtime.py)、[site_agent.py](opt/netconfig/netconfig/site_agent.py)、[site_collectors.py](opt/netconfig/netconfig/site_collectors.py)。

### PAU · 暫停、維護與排程

原始清單第 7 項 · P1 · 啟用方式／規劃：optional_monitoring_schedules

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| PAU-01 | Sensor／Device／Group 暫停恢復 | 部分實作 | 可從物件頁操作，狀態與恢復時間一致。 |
| PAU-02 | 5／60 分鐘及 24 小時快速暫停 | 部分實作 | 到期自動恢復，重啟不遺失。 |
| PAU-03 | 一次性維護視窗 | 已有來源功能 | 已有原因、維護紀錄與取消，抑制告警仍保留事件。 |
| PAU-04 | 週期、跨日與時區排程 | 待實作 | 可預覽下次時間，夏令時間不重複套用。 |
| PAU-05 | 停止檢查與只停通知 | 部分實作 | 資料、歷史及通知語義明確，Paused 不能寫成 Up。 |
| PAU-06 | 維護結束後恢復等待 | 待實作 | 服務啟動期間不立刻洗出整批故障。 |
| PAU-07 | 原因、操作者、期限及稽核 | 部分實作 | 能查目前政策及設定者，不只顯示 Paused。 |

已核對的來源入口：[monitor_schedule.py](opt/netconfig/netconfig/monitor_schedule.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[web_operator_workflow.py](opt/netconfig/netconfig/web_operator_workflow.py)。

### NOC · 自訂 Dashboard、地圖與 NOC

原始清單第 8 項 · P2 · 啟用方式／規劃：optional_noc_views

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| NOC-01 | 站點與群組健康總覽 | 部分實作 | 下鑽故障設備及監控，過期結果不能顯示目前 Up。 |
| NOC-02 | Widget 選擇、排序與保存 | 待實作 | 使用者能存不同站點和值班看板。 |
| NOC-03 | 小型心跳圖與多 Channel | 部分實作 | 同頁看 CPU、Memory、VPN、磁碟，滑鼠和鍵盤可查值。 |
| NOC-04 | 延遲、丟包與流量 Top | 部分實作 | 範圍、單位與新鮮度一致。 |
| NOC-05 | 告警、待辦、SLA、維護 Widget | 部分實作 | 必要審批待辦不因隱藏區域消失，遵守權限。 |
| NOC-06 | 全螢幕自動刷新 | 部分實作 | 不重置篩選與滾動，也不延長閒置登入。 |
| NOC-07 | 拓撲、站點及服務地圖 | 部分實作 | 讀保存證據，GET 不偷偷啟動掃描。 |
| NOC-08 | 多時間序列對照 | 待實作 | 可比較不同設備同時間資料，缺口不畫成 0。 |
| NOC-09 | 分享範圍與撤銷 | 部分實作 | 不能用可重用管理員 token 建公開看板。 |

已核對的來源入口：[operations_correlation.py](opt/netconfig/netconfig/operations_correlation.py)、[web_mc9.py](opt/netconfig/netconfig/web_mc9.py)、[web_traffic.py](opt/netconfig/netconfig/web_traffic.py)、[web_ui.py](opt/netconfig/netconfig/web_ui.py)。

### NTF · 通知、升級與送達政策

原始清單第 9 項 · P1 · 啟用方式／規劃：optional_notification_policies

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| NTF-01 | Down、Recovery 與確認 | 部分實作 | 同故障持續存在不能每輪建立新告警。 |
| NTF-02 | 延遲 Down 與持續門檻 | 待實作 | 持續達時限才通知，恢復條件另設。 |
| NTF-03 | 重複提醒與未確認升級 | 待實作 | 重複間隔、升級及停止條件可設定。 |
| NTF-04 | 分層通知繼承 | 待實作 | 能查每群組、設備、Sensor 的有效收件政策。 |
| NTF-05 | 值班、時段及假日路由 | 待實作 | 按時區選人，沒有匹配值班時有可見處置。 |
| NTF-06 | 去重、摘要、維護抑制 | 部分實作 | 不洗信，原始事件仍可追查。 |
| NTF-07 | SMTP／Microsoft 365 Email | 已有來源功能 | 已有 SMTP/OAuth 與憑證參照、有限重試及紀錄。 |
| NTF-08 | Webhook／Teams／Slack | 待實作 | vault 憑證、連線與重試有界，Off 停止送出。 |
| NTF-09 | 預覽、測試與送達歷程 | 部分實作 | 區分排隊、送出、拒收及重試耗盡。 |
| NTF-10 | 精簡通知與 Web 處理連結 | 部分實作 | 原因、值、時間及連結優先，不強制寄 2/30 天大圖。 |
| NTF-11 | 短效可撤銷 Email 操作 | 待實作 | 確認或暫停連結要有角色、期限、重放保護和稽核。 |

已核對的來源入口：[mailer.py](opt/netconfig/netconfig/mailer.py)、[oauth.py](opt/netconfig/netconfig/oauth.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[workspaces.py](opt/netconfig/netconfig/workspaces.py)。

### ADP · 監控類型完整擴充目錄

原始清單第 10 項 · P1 · 啟用方式／規劃：per_adapter_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| ADP-01 | ICMP Ping 多值檢查 | 待實作 | IPv4/IPv6，封包數、超時、平均/最小/最大/丟包；權限錯誤不能當 Down。 |
| ADP-02 | Ping jitter 與多站觀測 | 待實作 | 抖動定義、樣本數及觀測來源可查。 |
| ADP-03 | DNS 與期望答案 | 待實作 | 選 DNS server、類型、期望答案及延遲。 |
| ADP-04 | NTP／SNTP offset | 待實作 | 顯示偏差、延遲和同步品質，不只測 UDP/123。 |
| ADP-05 | TCP 連線與延遲 | 已有來源功能 | 既有 open/closed、保存、告警及顯示。 |
| ADP-06 | UDP 協定層測試 | 部分實作 | 無回覆只能未知，要有 DNS/NTP 等協定回應才能確認。 |
| ADP-07 | HTTP／HTTPS 狀態及延遲 | 已有來源功能 | URL、期望狀態、診斷及 TLS 資料可保存。 |
| ADP-08 | HTTP 內容、JSON 與登入流程 | 部分實作 | 有界擷取指定數值，認證不進日誌。 |
| ADP-09 | TLS chain／主機名／期限／OCSP | 部分實作 | 已有部分驗證，鏈缺漏、信任與撤銷狀態需分開。 |
| ADP-10 | SQL Server 只讀查詢與同步判定 | 待實作 | 低權限、限時限列，is_abnormal 等欄位轉 Channel，不自動猜同步語義。 |
| ADP-11 | PostgreSQL／MySQL／Oracle 查詢 | 待實作 | 各驅動有只讀限制和驗證，不開放任意管理 SQL。 |
| ADP-12 | Linux CPU／Memory／Filesystem／I/O | 部分實作 | SNMP/Vendor 基礎已有，核心、掛載點及缺值須正確分組。 |
| ADP-13 | Linux systemd／process／load | 部分實作 | 要有獨立服務與程序 Sensor，不用備份設定代替監控。 |
| ADP-14 | Windows service／process／disk／performance | 部分實作 | 現有系統基礎不等於完整 WMI/WinRM/PerfCounter Adapter。 |
| ADP-15 | VMware vCenter／ESXi／VM／Datastore | 待實作 | 低權限 API，資源、主機/VM 關係可分組。 |
| ADP-16 | Hyper-V／Cluster／VM | 待實作 | 固定只讀查詢與權限、超時，不假裝 VMware Adapter 兼容。 |
| ADP-17 | DHCP／LDAP／RADIUS | 待實作 | 測協定與驗證語義，不只看 port open。 |
| ADP-18 | SMTP／IMAP／POP／郵件往返 | 待實作 | 服務檢查和可選測試寄信分開，只有明確啟用才送測試信。 |
| ADP-19 | UPS／Storage／RAID／PSU／Fan／Temp | 部分實作 | Vendor MIB 基礎已有，硬體狀態、單位與限值仍須對應。 |
| ADP-20 | FortiGate VPN／HA／Session／資源 | 部分實作 | 轉為分組 Sensor 和心跳圖，不只堆原始 OID 列。 |
| ADP-21 | AWS／Azure／Microsoft 365 | 待實作 | 最小權限 API、請求預算、受控範本及 vault 憑證。 |
| ADP-22 | Container／Kubernetes | 待實作 | 節點、容器、工作負載及資源，限制高基數標籤。 |
| ADP-23 | 自訂 SNMP／REST／JSON Sensor | 部分實作 | 統一 Channel 對應、縮放、門檻和預覽。 |
| ADP-24 | 受控自訂程式 Sensor | 待實作 | 只允許管理員登記程式，限輸出、時間、資源與權限。 |

已核對的來源入口：[appmon.py](opt/netconfig/netconfig/appmon.py)、[portmon.py](opt/netconfig/netconfig/portmon.py)、[snmp.py](opt/netconfig/netconfig/snmp.py)、[structured_protocols.py](opt/netconfig/netconfig/structured_protocols.py)、[vendor_profiles.py](opt/netconfig/netconfig/vendor_profiles.py)。

### NET · 網路拓撲、路徑與品質

補充產品能力 · P0 · 啟用方式／規劃：existing_and_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| NET-01 | LLDP／CDP 實體鄰居 | 部分實作 | 學到 MAC 不足以證明實體直連。 |
| NET-02 | L2／L3／Combined 分層 | 部分實作 | 實體、路由和推論分開模型與圖例。 |
| NET-03 | Static／VRF／next-hop | 部分實作 | 同網段 next-hop 不消失，不同 VRF 不混用。 |
| NET-04 | 過期路由可見及更新 | 部分實作 | 最後已知路徑標過期並可更新，一小時後不能無聲消失。 |
| NET-05 | ARP／FDB／Trunk 端點關聯 | 部分實作 | 保留原始證據，可過濾與例外，不把未知 Access 當必然端點。 |
| NET-06 | IP→MAC→switch/port 查找匯出 | 已有來源功能 | 已有線索與匯出；不充分證據標 likely/歧義。 |
| NET-07 | 主動逐跳探測與歷史 | 待實作 | 區分保存路由模擬與實測路徑，探測有範圍和負載限制。 |
| NET-08 | WAN loss／latency／jitter／QoS | 待實作 | 量測或 IPSLA 指標有來源，未知不能猜。 |
| NET-09 | Wireless AP／client／radio | 待實作 | 控制器、AP 及漫遊訊號有正確來源。 |
| NET-10 | BGP／OSPF／路由鄰居 | 待實作 | 監控 session 和路由變化，不用靜態表代替協定健康。 |
| NET-11 | 版面、圖例、標籤及 diagram 匯出 | 部分實作 | 保存位置與網路證據分開，匯出能實際用作網路圖。 |

已核對的來源入口：[l3.py](opt/netconfig/netconfig/analytics/l3.py)、[endpoint_ports.py](opt/netconfig/netconfig/endpoint_ports.py)、[l3topology.py](opt/netconfig/netconfig/l3topology.py)、[topology.py](opt/netconfig/netconfig/topology.py)、[web_ui.py](opt/netconfig/netconfig/web_ui.py)。

### FLW · 流量分析與接收品質

補充產品能力 · P1 · 啟用方式／規劃：existing_and_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| FLW-01 | NetFlow v5／v9 | 已有來源功能 | 既有 parser/collector，v9 options/缺模板限制需宣告。 |
| FLW-02 | IPFIX／sFlow／其他方言 | 待實作 | 各協定有封包驗證，不因 UDP listener 存在就算支援。 |
| FLW-03 | exporter 身份與別名 | 部分實作 | 來源 IP、Host/IP 和 observation domain 可查與設定。 |
| FLW-04 | 來源／目的／服務／Connection 排名 | 已有來源功能 | 已有時段、篩選、圖與匯出。 |
| FLW-05 | DB 聚合、索引與查詢上限 | 部分實作 | 只讀最新 200,000 筆不能冒充完整長時間結果。 |
| FLW-06 | 採樣比例與 exporter 時間 | 待實作 | 吞吐率與總量要有正確採樣和時間語義。 |
| FLW-07 | sequence gap／UDP drop／模板期限 | 部分實作 | 區分沒收到、解不了、排隊滿及 DB 寫失敗。 |
| FLW-08 | 背壓與有界磁碟暫存 | 部分實作 | 不靠無上限 RAM 或資料庫掩飾寫入速度不足。 |
| FLW-09 | 方向、AS、QoS 與應用識別 | 部分實作 | port 猜服務不能冒充 DPI/NBAR，資料來源要宣告。 |
| FLW-10 | 7 天明細／30 天每日總量 | 已有來源功能 | 保留目前政策，缺口和彙總範圍可查。 |
| FLW-11 | 流量、健康、SLA 與拓撲聯動 | 部分實作 | 由繁忙介面下鑽來源目的，對照同時間健康。 |

已核對的來源入口：[netflow.py](opt/netconfig/netconfig/netflow.py)、[netflow_history.py](opt/netconfig/netconfig/netflow_history.py)、[web_traffic.py](opt/netconfig/netconfig/web_traffic.py)。

### CFG · 設定、合規與變更管理

補充產品能力 · P1 · 啟用方式／規劃：existing_and_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| CFG-01 | 備份、版本、Diff 及保留 | 已有來源功能 | 已有收集和 baseline，命令失敗不能存成正常設定。 |
| CFG-02 | Config Archive 全文搜尋 | 待實作 | 按內容、設備和日期找，結果受權限及脫敏限制。 |
| CFG-03 | 合規卡片、規則及修復說明 | 部分實作 | 三種設備用適當證據，沒資料不能 Pass。 |
| CFG-04 | 標準設定、範本與 Drift | 部分實作 | 例外、基準來源、差異和影響可查。 |
| CFG-05 | 審批、RBAC、分批套用及驗證 | 部分實作 | 沿用既有核准，不因分站繞過權限。 |
| CFG-06 | Rollback 與不確定結果恢復 | 部分實作 | 安全重試與待人工恢復分開。 |
| CFG-07 | 韌體／EOS／CVE 對照 | 待核對 | 先核對來源與型號對應，資料過期及適用性可查。 |
| CFG-08 | 受控韌體更新工作流程 | 待實作 | 映像校驗、備份、審批、維護、重啟及復原整體驗收。 |

已核對的來源入口：[campaigns.py](opt/netconfig/netconfig/campaigns.py)、[compliance.py](opt/netconfig/netconfig/compliance.py)、[store.py](opt/netconfig/netconfig/store.py)、[structured_changes.py](opt/netconfig/netconfig/structured_changes.py)、[workflow.py](opt/netconfig/netconfig/workflow.py)。

### INV · 資產、IPAM 與端點

補充產品能力 · P2 · 啟用方式／規劃：optional_ipam

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| INV-01 | 設備分類、群組、標籤及匯入 | 已有來源功能 | 既有清單及驗證，三類設備行為一致。 |
| INV-02 | 序號、型號、OS、模組 | 部分實作 | 欄位有來源和時間，缺資料不猜型號。 |
| INV-03 | 端點首次／末次及移動 | 部分實作 | 有界保留，學習路徑和真正移動分開。 |
| INV-04 | Subnet／IP 使用與保留 | 待實作 | 使用、保留、未知、到期分開，一次 Ping 沒回不等於空閒。 |
| INV-05 | IP 衝突及重複位址 | 待實作 | 多個一致觀測支持，可追到 MAC、介面和時間。 |
| INV-06 | DHCP／DNS 對照與更新 | 待實作 | 唯讀同步和寫入管理分開；寫入另走權限及稽核。 |
| INV-07 | CMDB 介接與欄位匯出 | 部分實作 | 可選欄位和範圍，不匯出明文憑證。 |

已核對的來源入口：[inventory.py](opt/netconfig/netconfig/inventory.py)、[network_intelligence.py](opt/netconfig/netconfig/network_intelligence.py)、[web_evidence.py](opt/netconfig/netconfig/web_evidence.py)。

### OPS · 可靠性、安全、API 與操作完成度

補充產品能力 · P0 · 啟用方式／規劃：core

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| OPS-01 | 保留期限、容量與清理進度 | 部分實作 | 7/30 天政策有界，清楚區分 SQLite 可重用頁面與 OS 空間。 |
| OPS-02 | 自己的延遲、佇列與失敗原因 | 部分實作 | 區分收集、排程、寫入及過期問題，提供可操作判定。 |
| OPS-03 | 所有 Adapter 排程與期限 | 部分實作 | Port/HTTP 已改，SNMP 及新增 Adapter 仍須逐項接通。 |
| OPS-04 | Off 真正停止工作及通知 | 部分實作 | 新模組要測 Web/API/CLI/排程，不僅藏選單。 |
| OPS-05 | RBAC、登入期限、Vault 及稽核 | 部分實作 | 保留既有安全修正，新入口不能延長閒置登入或全域解鎖。 |
| OPS-06 | 設定、測試連線及操作回饋 | 部分實作 | 不用使用者手寫 SQL 才能操作功能，錯誤能指向處理方法。 |
| OPS-07 | 選單分類、命名、手機及鍵盤 | 部分實作 | 分類辨識、深淺色與長名稱可用，文案不塞內部工程代號。 |
| OPS-08 | REST API／SIEM／ITSM 整合 | 部分實作 | 新入口有穩定契約與權限，沿用現有 SIEM 介接而非重造 SIEM。 |
| OPS-09 | 升級、回復、備份與版本顯示 | 部分實作 | 核對完整性、保留既有資料與設定，不覆寫已交付 RPM。 |
| OPS-10 | 真實環境及規模驗證 | 部分實作 | Linux、PostgreSQL、廠牌和規模證據分開，不用模擬冒充實機 PASS。 |

已核對的來源入口：[history_maintenance.py](opt/netconfig/netconfig/history_maintenance.py)、[optional_features.py](opt/netconfig/netconfig/optional_features.py)、[supportability.py](opt/netconfig/netconfig/supportability.py)、[web_security_runtime.py](opt/netconfig/netconfig/web_security_runtime.py)、[workspaces.py](opt/netconfig/netconfig/workspaces.py)。

## 官方對照來源

核對日期：2026-12-04。這些連結不代表每一家都提供本表所有細項。

- [PRTG Channel](https://manuals.paessler.com/sensor_channels_settings.htm)
- [PRTG Dependencies](https://manuals.paessler.com/dependencies.htm)
- [PRTG Inheritance](https://manuals.paessler.com/device_settings.htm)
- [PRTG Probes](https://manuals.paessler.com/remote_probes_and_multiple_probes.htm)
- [PRTG Notifications](https://manuals.paessler.com/notifications.htm)
- [PRTG Reports](https://manuals.paessler.com/reports.htm)
- [PRTG Sensor catalogue](https://www.paessler.com/manuals/prtg/list_of_available_sensor_types)
- [SolarWinds NPM](https://www.solarwinds.com/network-performance-monitor)
- [SolarWinds NetPath](https://documentation.solarwinds.com/en/success_center/npm/content/npm-discover-your-network-paths.htm)
- [SolarWinds NTA](https://www.solarwinds.com/netflow-traffic-analyzer)
- [SolarWinds NCM](https://www.solarwinds.com/network-configuration-manager)
- [SolarWinds SAM](https://www.solarwinds.com/server-application-monitor)
- [SolarWinds UDT](https://www.solarwinds.com/user-device-tracker)
- [SolarWinds IPAM](https://www.solarwinds.com/ip-address-manager)

## 版本與驗證界線

本次只更新清單、文件與清單驗證工具，不修改監控執行邏輯、不建立 RPM，也不把既有 67.16 RPM 當成已包含後續來源修改。既有實作與測試證據保留；新清單本身不產生新的執行測試或正式上線 PASS。
