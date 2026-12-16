# Ping 與 Channel 操作

此文件對應 2026-12-06 來源功能；既有 67.16 RPM 未包含這批更新。

1. Settings → Features 開啟 ICMP Ping。
2. 開啟設備 Monitoring，展開 Ping settings，勾選 Enable Ping。
3. 設定每次 1–10 個封包、100–5000 ms 回覆超時、10–86400 秒檢查間隔。
4. Save Ping settings，再用 Check Ping now；設備上方 Check now 也會包含 Ping。
5. Overview 及 Monitoring 提供延遲與丟包小圖，滑鼠或鍵盤聚焦點可看值。
6. Channels, limits and history 可選主值及 Warning/Critical 上下限；下一次檢查套用。
   下限是嚴格小於，上限是嚴格大於；留空停用該數值限值。
   無回覆的 Reachable=false 對應 Critical；可設定該通道的確認時間。

主值是顯示及相容舊告警歷史的值；整體狀態仍考慮必要與有上下限的通道。
預設任意丟包 Warning，全部丟失 Critical。可達性 Up 與 Channel 健康不同，
例如設備仍可回覆，但延遲超限，會是 Up 並有健康告警。

使用設備的 Host/IP；HTTP(S) URL 只取 hostname。支援 IPv4/IPv6/名稱，
由執行控制器解析。不能指定任意 shell 指令。觀測控制器身份與實際封包、
回覆及 jitter 樣本對數都會保存，並可由 API 查閱。
Jitter 是此次成功回覆 RTT 的相鄰差絕對值平均，並非單向網路 jitter；
少於兩個可比較 RTT 或 Windows <1ms 時保持未知。Down at this check 是
0/100 的當次結果，不是經時間加權的 SLA。每通道現已支援確認時間與恢復緩衝。

缺少 iputils、權限、DNS、超時或無法辨識輸出都顯示 Unknown，不能算正常或
假裝取得 Down。Linux 執行工具使用 C locale；Windows 非英文輸出若不支援
會明確 Unknown。背景檢查受 Settings → Monitoring 的總執行期限及 worker
數量限制；超過執行期限不追補漏掉輪次。預設 20 秒總期限，與單封包回覆
超時不同。工具相依由下一次 RPM 建置的 iputils dependency 安裝。

這批不變更 systemd 權限，也不自動放寬系統 ICMP 群組／SELinux。
AlmaLinux 實際服務必須另外確認 iputils 及 netconfig 服務帳戶的 ICMP
datagram socket 權限；Windows loopback 成功不能證明 AlmaLinux 服務已通過。

關閉全域開關或每設備 Ping 後停止新工作及告警通知；保留歷史可讀。
既有 Ping 告警標記監控停用，不寄出虛假恢復。重新啟用需要新採樣才能
恢復目前 Up。更改目標或 Channel 設定、結果超過三個間隔（至少 30 秒）
時，顯示 Unknown；停用設備或功能則 Paused。

詳細歷史每次檢查一列 JSON 包含所有 Channel，另有一筆相容舊 Sensor 告警
的主值；不是每通道一組重複歷史。明細最多 7 天，日 8–30 保存每日每通道
count/sum/min/max/avg；每日平均不假裝完整 uptime。背景清理只處理有界批次。
SQLite 至少留 2 GiB：不足暫停歷史寫入，目前狀態仍更新；歷史寫入失敗
顯示原因類型，不洩露連線秘密。清理不會自動縮小 SQLite 已配置檔案。
本批只有新增小型資料表，不會掃描或重寫既有數億筆採樣。

Web 的刷新每 15 秒讀已保存結果，不做探測、不延長登入期限；只替換結果，
不覆蓋使用者正在編輯的設定。圖顯示最新 240 筆；缺值會斷線，其他時間
範圍可用 API 讀取有界明細，較舊資料另呈每日摘要。

CLI：
~~~text
netconfig ping configure DEVICE --enabled on --packets 4 --interval 60 --timeout-ms 1000
netconfig ping status DEVICE
netconfig ping configure DEVICE --enabled off
~~~
CLI 以服務的 NETCONFIG_HOME 執行；只更改該資料目錄，系統 shell 使用者按
既有管理者邊界授權。status 為唯讀；未指派設備可使用 Web 共用 Check now。
Site collector 指派設備由分站排程執行，不提供中央手動探測。
REST 契約見 [API.md](API.md)。API 與 CLI 的設定入口也受選配開關約束。

Site collector 指派的設備不會由中央重複探測。SITE-03 獨立來源候選版已
接通遠端 IPv4／IPv6 Ping：需同時啟用 ICMP Ping 與 Site collectors，並在
設備 Monitoring 啟用 Ping。結果沿用同一 Sensor／Channel、來源身份、原始
時間及告警流程；離線舊結果只追加 history-only 歷史，不改目前健康。真實
分站網路、AlmaLinux ICMP 權限及 PostgreSQL qualification 仍 NOT_RUN。
新 Channel UUID 與歷史在設備改名後保留；未將所有舊 Sensor 歷史搬到新模型。
既有 SNMP、TCP/UDP、HTTP/TLS、Vendor graph 和告警入口持續可用。

## 減少反覆告警：確認時間與恢復緩衝

Channels, limits and history → Confirm alerts and recovery 提供：

- Confirm issue (s)：符合新 Warning／Critical 條件多久才確認。
- Confirm recovery (s)：符合改善條件多久才降級或恢復；第一次正常也需確認。
- Recovery margin：數值通道的恢復緩衝，單位和該通道一致；布林與文字對照不適用。

空白／0 立即套用；時間可為 0–86400 秒，須有限數值。正時間至少需要兩筆
同條件有效採樣，且實際採樣跨度達到要求，最早於下一筆符合條件的檢查確認。
不會憑背景時鐘或重新整理頁面自行成熟。這表示採樣間隔會影響確認時點。

例如平均延遲 Warning above=100ms、margin=10ms、issue=30s、recovery=60s：
超過 100ms 的短暫尖峰不立即告警，持續採樣超限至少 30s 才確認；
之後 95ms 仍保持異常，須降到 90ms 或以下並持續有效採樣至少 60s 才恢復。
若是下限 20、margin=5，恢復須達 25 或以上。同一 Channel 的 Warning、
Critical 有各自的門檻緩衝；降級也需恢復確認。不同新狀態會重開等待。緩衝只用於已確認異常，尚未確認的短尖峰不能靠緩衝繼續累計超限；恢復等待中一旦離開安全範圍，會重新計時。

Observed condition 是當次原始判斷，Confirmed health 是實際參與告警的狀態。
Confirmation 說明等候狀態與已觀測跨度；數字只隨新採樣更新。
Unknown 中斷等待，不能滿足恢復條件，也不能令過時正常值繼續假裝健康。
長間隔（Ping 為三個檢查間隔，至少 30 秒）或控制器、目標、政策改變都會
重新等待；同一控制器正常重啟可讀取小型目前狀態接續確認。關閉 Ping 清除
等待狀態並停止通知，不假裝有一筆恢復採樣。

Reachable 及 Packet loss 各自判斷。若只延遲 Reachable，Packet loss 的預設
即時門檻仍可能先告警；要延後全部無回覆告警，需同時檢視兩個通道。
目前只保留每 Sensor 一份等待狀態，不建立計時採樣；原有 7/30 保存不延長。
此批為來源功能，並非已部署或完成 PostgreSQL／AlmaLinux 實機驗證。

