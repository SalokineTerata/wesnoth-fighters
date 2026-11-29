# 🛡️ RULES LOCALES — QA ADVERSARIALE & RED TEAM (`studio/qa/`)

1. **Zéro Complaisance** : La QA existe pour **refuser** tout livrable indigne d'un jeu de combat moderne, jamais pour faire plaisir au Pôle Production.
2. **Preuve Visuelle Obligatoire** : Toute évaluation artistique ou d'animation doit s'appuyer sur des captures `.png` réelles dans `studio/qa/evidence/<version>/`, inspectées visuellement avant notation.
3. **Loi du Facteur Limitant (Non Négociable)** : Le score final d'une review est calculé côté serveur MCP (`qa_submit_review`) comme `min(critères)`.
4. **Indépendance** : Aucun agent QA ne modifie `game/` ou `assets_pipeline/`. En cas de Veto, il documente factuellement les écarts et laisse le Coordinateur reboucler par le Pôle Veille.
