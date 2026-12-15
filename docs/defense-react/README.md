# DSP-CMA 课程答辩演示文稿（ReactJS + PowerPoint）

直接打开 [离线交互答辩稿](DSP-CMA-课程答辩.html) 或 [可编辑 PowerPoint](DSP-CMA-课程答辩.pptx)。

## 视觉与版式说明

- **版式体系**：遵循 Apple Design System 极简画廊式版式（零卡片阴影、零装饰渐变、细线留白、深绿 / 纯白 / 浅灰绿纸面交替）。
- **主题配色**：全套幻灯片采用一致的深绿主题色系（`#00561f` 主绿、`#092519` 深绿暗面、`#9bdbaf` 暗面亮绿、`#eaf4ed` 浅绿底、`#f3f6f3` 纸面）。
- **配图配色**：7 张 300 DPI 配图完整保留原有 5 色蓝紫粉配色（`#465EA6 / #84A7E8 / #CEE1F2 / #FAE3F6 / #D59CC2`），来源为 `results/defense_figures/`。
- **单一数据源**：React 交互网页与可编辑 `.pptx` 共用 `src/slides-data.js`，公式由 `xelatex + pdftocairo` 编译为 288 DPI 透明 PNG 嵌入。

## 本地开发与重新构建

```bash
cd docs/defense-react
pnpm install --ignore-workspace
npm run build        # 构建 Vite 产物并打包单文件离线 HTML
npm run export:pptx  # 生成可编辑 16:9 PowerPoint (.pptx)
```

网页版支持方向键 / 空格翻页、顶部「目录」跳页、「讲稿」查看三人完整演讲稿，以及「打印」导出 PDF。
