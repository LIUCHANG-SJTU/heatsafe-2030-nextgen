# HeatSafe Intelligence Demo

1. Start FastAPI on port 8000 and the Vite dashboard.
2. Click the Top-1 grid, open **HeatSafe Intelligence**, and ask: `为什么这个区域风险高？`
3. Show the grounded answer and Evidence cards for risk, population, LST, green fraction, and contributions.
4. Ask: `它和第二名有什么不同？` and show the deterministic comparison path.
5. Ask: `找出高暴露但绿地条件较好的区域。` Select **在地图中查看** on the returned evidence to highlight real grids.
6. Ask: `这个 risk 是死亡概率吗？` The Agent must explain the relative-within-demo-AOI scope.
7. Ask: `如果绿地增加20%，风险会下降多少？` The Agent must refuse unsupported counterfactual numbers and point to the M5C boundary.

Provider outage fallback is explicit: the UI shows `DETERMINISTIC FALLBACK` and still presents real M4C1 evidence.
