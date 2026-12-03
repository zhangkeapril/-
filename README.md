# 日度汇市分析

面向企业真实结售汇需求的静态外汇市场简报，包含日度与月度报告、货币指数和人民币中间价走势页面。

## 本地预览

需要 Python 3.10 或更高版本。在项目根目录运行：

```powershell
python -m http.server 8765 --directory site
```

然后打开 <http://127.0.0.1:8765/>。

## 项目结构

- `index.html`：报告页面及内嵌页面数据。
- `charts/`：图表 SVG 文件。
- `site/`：可直接预览和部署的静态站点文件。
- `training_notes_extract.txt`：项目自有培训笔记摘录。
- `tools/update_site.py`：更新报告页面内容。
- `tools/publish_surge.py`：将静态站点发布到 Surge。
- `tools/reframework_analysis.py`、`tools/reframework_text.py`：报告分析与文本处理工具。
- `tools/parity_history.py`：人民币中间价历史数据。

页面和报告数据目前是静态文件；公开仓库不会自动获取实时行情或生成每日新报告。

## 更新与发布

更新脚本默认修改项目根目录的 `index.html`。发布前应先确认 `site/` 中是希望上线的版本。

发布到 Surge 时，需要先在当前 shell 或 CI 密钥管理中设置 `SURGE_TOKEN`，不要把令牌写入代码或提交到仓库。然后在项目根目录运行：

```powershell
python tools/publish_surge.py fx-daily-zhangke.surge.sh site
```

可先用 `--dry-run` 检查打包结果。正式发布前请确认域名归你所有，并检查即将发布的文件。

## 公开前的内容与授权检查

当前 HTML 和更新脚本内嵌了市场数据、报告文字及来源说明；项目也包含自有培训笔记摘录。第三方数据和来源材料应按其许可与使用条款保留署名及限制说明。临时抓取/测试文件不会纳入版本控制。

本仓库的 MIT 许可证仅适用于项目原创代码和原创静态资源；第三方数据、报告内容及引用材料不因该许可证获得再分发授权。

## 免责声明

页面内容仅作信息参考，不构成投资、交易或结售汇建议。行情、事件日历及计算结果可能存在延迟或误差；请以数据提供方和交易对手的正式信息为准。