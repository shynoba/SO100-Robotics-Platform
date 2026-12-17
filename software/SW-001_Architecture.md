# BP-SO100-SW-001 — Architecture logicielle

Révision 0.1 — 17 décembre 2026 — Projet personnel, document de travail.

Architecture proposée : acquisition caméra → inférence NCNN → validation géométrique → planification → contrôle ROS 2 → interface TTL. Le retour articulaire et la télémétrie alimentent l'interface et le journal.

États proposés : DÉSARMÉ (initial), PRÊT, ACTIF, DÉFAUT VERROUILLÉ. Le réarmement manuel ne déclenche jamais un départ ; une commande distincte est nécessaire. Toute perte de donnée critique entraîne la réaction définie par l'analyse des risques. L'arrêt indépendant ne doit pas dépendre de ROS 2 ni de la vision.

À implémenter et tester : identifiants de servos, limites, contrôle de fraîcheur, source autorisée, journal des défauts, tests sans matériel, gestion de redémarrage. Les noms de topics et le schéma de messages ne sont pas figés.
