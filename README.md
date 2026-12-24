# Job Hunter V0.8

[打开在线版](https://jjjshbs.github.io/AI-Job-hunter/) · [下载本地脚本](https://jjjshbs.github.io/AI-Job-hunter/job_tools.py)

## 本地自主选岗

使用 Python 3.9+，仅依赖标准库。从下载目录运行 `python job_tools.py --lesson` 可以离线查看预设动作与虚构岗位，不调用模型。

运行 `python job_tools.py` 打开本地页面。使用 AI 前需安装 Codex CLI 并用自己的 ChatGPT 账号登录。填写或导入档案，勾选自主选岗后搜索。Python 从已筛选的候选中执行搜索和详情读取，模型通过 JSON 选择动作，最多四轮，最终推荐最多三条。强制标题关键词会限制可搜索的范围。补充搜索四个平台会另外使用额度。

档案保存在脚本旁的 JobHunterData 目录。启用模型功能会将相应的偏好及岗位内容发送至 Codex。请勿填写敏感信息或提交本地档案。

## GitHub Pages 网页版

网页通过浏览器规则筛选公开岗位，支持本地档案、TXT 导入导出及工具调用示例。网页不运行 Python，也不会使用维护者的 Codex 登录。使用仓库根目录作为 Pages 来源，保留 dist 与根目录下的 job_tools.py。

每天新加坡时间 00:00，GitHub Actions 按计划执行 refresh.py，更新公开岗位并请求重新发布。个别来源读取失败时保留上次快照。岗位及申请资格以招聘原文为准。
