# S3 — Récupération Ethernet après saturation TCP

Scénario indépendant autorisé et exécuté une seule fois sur le S3. La [phase A est
acquise](ESP32_RESOURCE_LIFECYCLE_MEMORY_PROTOCOL.md#série-autonome-après-redémarrage-du-pc)
dans son périmètre Ethernet isolé, sur l’application normale `c679b274…`. Les
100 transitions ne sont pas à rejouer. Le FAIL de surcharge reste acquis pour
l’essai d’origine : 149 écritures drainées, une ambiguë et 56 trames validées par
sortie avant l’arrêt. Cette preuve ne localise pas la cause du blocage en aval.

## Déroulement et critères

1. **Préflight et référence OFF.** Réutiliser le lanceur autonome sur un volume
   neuf, sans socket Docker ni port C3. Vérifier l’application normale, les ports,
   le certificat épinglé et la configuration logique initiale. Armer le journal
   de restauration avant tout patch. Isoler l’entrée et les destinations réelles
   pendant le banc. Relever les ressources et les compteurs d’allocation à froid
   après la désactivation des sept endpoints. Toute perte d’incarnation pendant
   l’essai invalide la preuve. Un redémarrage du lanceur avec un journal armé
   conduit uniquement à la restauration.
2. **Provoquer une seule saturation contrôlée.** Six sorties lues et un second
   client caster lent, sur la fixture Ethernet privée. Conserver la charge
   prévue de 500 créneaux à 100 trames/s et un payload de 1 023 octets. Dès le
   premier timeout du `drain()` TCP de 1 s, le producteur s’arrête. Garder la
   tentative ambiguë, le journal intégral et tous les reçus observés. Un timeout
   générique de sonde ou de commande ne constitue pas un déclencheur valide.
   Si le timeout de la source ne se reproduit pas, classer le stimulus
   **NON REPRODUIT** et clôturer. Aucun nouveau pulse de saturation automatique.
3. **Vérifier le retrait avant de reconnecter.** Fermer les deux sockets caster
   côté banc sans réinjecter leurs buffers. Appliquer OFF aux sept endpoints dans
   une seule révision. Dans la borne existante de 25 s, exiger leurs états désactivés
   sans erreur et zéro connexion de l’ancienne fixture. Le journal d’émission et
   les compteurs de connexion doivent rester figés depuis le timeout. Arrêter
   ensuite l’ancien processus de fixture et vérifier son code de sortie. L’image
   normale n’exporte pas les tickets individuels du diagnostic OOM. Les closures
   observables et le contrat de retrait déjà testé constituent la preuve dans
   ce scénario. Un unique `ConnectionResetError` sur la lecture de l’ancienne
   connexion source authentifiée peut être conservé comme fermeture non gracieuse
   si l’événement est horodaté après l’envoi de la commande OFF acquittée et avant
   la confirmation du retrait. L’incarnation du producteur, le numéro de connexion
   et l’horloge doivent correspondre. Tout autre reset, erreur sans chronologie ou
   perte d’une preuve obligatoire bloque la reprise. La fixture confirme de nouveau
   zéro connexion et zéro gestionnaire actif à la sortie, avec journal et compteurs
   sources inchangés depuis le timeout.
4. **Contrôler le retour à l’état quiescent.** Recueillir deux relevés `memory`
   avec les endpoints OFF, séparés par un délai fixe de 2 s et une sonde HTTPS.
   Exiger les gardes opérationnelles existantes (96 Kio libres et 32 Kio de bloc
   contigu), l’absence de nouveau refus SDK/allocateur, aucun accroissement des
   allocations vivantes et au plus 4 096 B de recul de l’espace ou du bloc maximal
   de l’arène entre relevés, comme dans la comparaison détaillée de A.
   L’état à froid, l’état retiré et l’état final sont conservés séparément. Un
   historique normalement retenu après `Stop` ne dispense pas de prouver que
   les sockets sont fermés, et son maintien ne prouve pas une fuite. La cible de
   150 Kio reste indicative. Les seuils de protection ne changent pas.
5. **Repartir sur des connexions neuves.** Lancer une nouvelle fixture avec un
   identifiant de session et des identifiants de test distincts. Réactiver les
   sept endpoints et valider une connexion neuve sur chaque port. Ouvrir un
   nouveau client caster et vérifier que les six flux sont vides avant émission.
   Envoyer **800 trames à 20 trames/s pendant 40 s**, sans rattrapage des créneaux
   manqués, avec les paliers HTTPS prévus. Comparer les six captures RTCM au
   journal complet des écritures drainées, avec CRC24Q, ordre, séquences,
   incarnation et horodatages postérieurs à l’arrêt de l’ancienne fixture.
   Une vieille trame, un reliquat ou un doublon compte comme un échec. Rapporter
   les latences p50/p95/p99/max, les marges et erreurs de routage. Appliquer OFF
   une dernière fois et vérifier les gardes et compteurs au relevé terminal.
6. **Restaurer indépendamment du verdict.** Stopper toutes les fixtures puis
   rétablir les paramètres sauvegardés, vérifier les identités et les services
   d’origine et désarmer le journal après preuve. Préserver la première erreur
   et les données de nettoyage séparément.

Les résultats restent distincts : surcharge initiale **FAIL** dans son rapport,
stimulus du nouveau scénario (timeout source confirmé ou non reproduit), retrait
et mémoire au repos, puis récupération **PASS / FAIL / NON QUALIFIÉE**. Une
récupération réussie ne ferait pas passer la surcharge. La surcharge, les délais,
les tailles de buffers et le firmware restent inchangés. La préparation a été vérifiée hors matériel avant l’autorisation et l’exécution
unique de cette campagne.

## Préparation hors matériel

Le mode `--recovery-only` du lanceur autonome utilise un volume et un pointeur
locaux dédiés. Il ne contient aucun appel à la boucle des 50 cycles. Le paquet
peut être vérifié sans réseau ni USB dans Docker. Les tests hors matériel
vérifient le délai réel de `drain()` utilisé par la fixture, le rejet des timeouts
non liés à l’émission, la fermeture avant reconnexion et le refus des données
anciennes ou d’un pulse incomplet. Le redémarrage du conteneur de démo sur
journal armé sélectionne la restauration sans lancer de nouveau scénario.

Le paquet préparé a été utilisé une seule fois, après vérification de l’exclusivité
du port du S3. Les commandes et les chemins des preuves privées restent consignés
dans le checkpoint local.


## Résultat de la campagne physique unique

| Étape | Verdict et preuve |
| --- | --- |
| Préflight et isolation | **PASS.** BIN normal `c679b274…` et préfixe protégé vérifiés en lecture seule. UART et ESP-NOW arrêtés pour ce banc Ethernet, sept endpoints de test. Journal armé avant modification temporaire. |
| Stimulus de saturation | **Timeout source confirmé.** Le `drain()` TCP de 1 s a expiré sur la 151ᵉ tentative, commencée environ 1,50 s après la première. 150 écritures drainées, une ambiguë et aucune nouvelle écriture après le timeout. Les six captures contiennent le même préfixe de 55 trames CRC-valides. La surcharge reste **FAIL**. |
| Retrait | **NON QUALIFIÉ.** Les deux sockets caster ont été fermées côté banc sans erreur et les sept endpoints ont été observés `disabled`. La fixture a ensuite rapporté `ConnectionResetError` sur l’ancienne connexion source. Le journal d’écriture n’a pas avancé. Le protocole exigeait l’absence d’erreur nouvelle. Il n’a pas atteint la preuve terminale d’une fixture à zéro connexion ni la double mesure mémoire après retrait. Le motif du reset TCP n’est pas établi. |
| Récupération à 20 trames/s pendant 40 s | **NON EXÉCUTÉE.** Aucune nouvelle fixture ni émission de récupération après le rejet du retrait. |
| Restauration | **PASS.** Configuration logique et blobs d’identité relus à l’identique, BIN normal vérifié, HTTPS épinglé, flux NTRIP actif et démarrage radio constatés après arrêt du conteneur. Journal `RESTORED` et désarmé. Aucune erreur de nettoyage. |

Le relevé avant surcharge indiquait 181 811 B libres en SRAM et 77 824 B de
bloc contigu. Sur les six réponses HTTPS du banc, le minimum échantillonné était
180 807 B libres et 77 824 B de bloc contigu. Le minimum historique SDK est resté
à 119 020 B. Après désactivation observée, la sonde a relevé 183 687 B libres en
SRAM et 7 182 512 B libres en PSRAM. Les gardes de 96/32 Kio sont respectées aux
points mesurés. Ces sondes ne prouvent pas la stabilité post-saturation. Le
relevé détaillé initial enregistre une arène de 1 Mio et zéro refus SDK. Aucun
relevé détaillé final après retrait n’a été exécuté, donc aucun bilan terminal
d’allocations n’est déduit. Les empreintes des relevés et la tentative ambiguë
sont conservées dans l’archive privée.

## Bilan consolidé SRAM/PSRAM

- **Cycle de vie isolé qualifié.** Les 50 cycles et 100 transitions Ethernet sont
  définitivement PASS dans leur périmètre, avec 150/150 trames par sortie. Les
  médianes de SRAM libre à chaud sont passées de 182 439 à 182 443 B et le plus
  grand bloc est resté à 77 824 B. Aucun accroissement des allocations de
  propriétaires ni recul de l’arène au-delà de la tolérance. Ce verdict couvre
  la fenêtre mesurée sur le même démarrage. Il est distinct du premier essai
  interrompu et des essais historiques avec radio.
- **Défaillance d’allocation qualifiée séparément.** L’OOM diagnostique 64 Kio a
  démontré le refus privé, le nettoyage et 43/43 trames de récupération dans son
  scénario dédié. L’application normale utilise l’arène PSRAM privée de 1 Mio.
  Le bilan statique de cette image n’est pas déduit des mesures du diagnostic.
- **Limites ouvertes.** La surcharge à 100 trames/s a de nouveau expiré côté
  source. Le reset TCP observé au retrait empêche de qualifier la reprise à
  20 trames/s. Il ne prouve ni une fuite SRAM/PSRAM ni une panne de routage. La
  cible de 150 Kio est atteinte aux points d’échantillonnage sous cette charge
  Ethernet, tandis que le minimum historique de boot reste distinct. La
  coexistence UART/radio et l’endurance complète restent hors de ce verdict.

Resource Lifecycle reste **PARTIAL / HARDWARE_REQUIRED** pour la surcharge et la
récupération. L’exécution autorisée a été consommée. Aucun redémarrage du scénario,
rejeu de A ou OOM, flash, commit ou push.


## Relecture du reset et correction hors matériel

La dernière écriture ambiguë sert d’origine temporelle. Le journal enregistre
ensuite la génération de configuration OFF 201 à +2,145 s et un statut des sept
endpoints `disabled` à +3,925 s. La capture de fin de pulse ne signalait aucune
erreur. L’archive finale contient un seul `ConnectionResetError`, sur le slot de
la source. Entre ces deux captures, le journal d’émission et ses compteurs sont
identiques. Le banc de cette exécution n’horodatait pas chaque erreur de socket
et ne consignait pas la fenêtre de transmission de la commande OFF. Le reset est
compatible avec un retrait non gracieux, mais les relevés ne permettent pas de
prouver qu’il est intervenu après la demande OFF. Le résultat historique reste
**NON QUALIFIÉ** pour le retrait et la récupération.

Le banc corrigé conserve l’erreur, sa phase de lecture sur une connexion établie,
son horodatage monotone et son identité. Le reset n’est admissible que dans la
fenêtre comprise entre la transmission de la commande série OFF, acquittée puis
confirmée par sa génération, et l’observation des endpoints désactivés et des
connexions disparues. Il est enregistré distinctement comme fermeture non
gracieuse. Une erreur antérieure, ultérieure, du mauvais socket, de l’en-tête ou
du nettoyage ne passe pas ce contrôle. Un dernier instantané pris après fermeture
des écouteurs et terminaison des gestionnaires doit encore prouver le même état.

Les deux relevés de stabilité quiescente, les gardes 96/32 Kio et 48/16 Kio, la
preuve de zéro nouvelle émission et les nouvelles connexions pour les 800 trames
restent obligatoires. La qualification de récupération reste indépendante des
FAIL de surcharge. Les tests hors matériel couvrent une réinitialisation réelle
sur TCP en boucle locale, l’identité et les bornes temporelles, les erreurs hors
périmètre et une reconnexion tardive avant l’arrêt. Le firmware, les buffers, les
délais et les seuils mémoire sont inchangés. Aucun nouveau banc matériel lancé.

## Résultat unique avec le banc corrigé

| Étape | Verdict et preuve |
| --- | --- |
| Surcharge | **FAIL.** Timeout du `drain()` TCP de 1 s à la 148ᵉ tentative, après 147 écritures drainées. Les six sorties ont capturé 54 à 55 trames avant l’arrêt. L’écriture ambiguë reste dans le journal. Ce relevé partiel ne fournit pas un bilan de pertes ni la cause du blocage en aval. |
| Retrait | **PASS.** `ConnectionResetError` horodaté 122,253 ms après l’envoi de la commande OFF, sur l’ancienne connexion source authentifiée. La génération OFF 205 est acquittée. Sept endpoints désactivés, zéro socket et zéro gestionnaire à la sortie de l’ancienne fixture, code de sortie 0. Le journal d’émission et les compteurs d’écriture sont inchangés. Le reset est conservé comme fermeture non gracieuse. |
| Mémoire avant reconnexion | **PASS.** Les deux relevés après retrait donnent 184 675 B de SRAM libre, 77 824 B contigus, 997 632 B libres dans l’arène et 966 656 B de bloc maximal dans l’arène. Aucun nouveau refus SDK ou allocateur. |
| Reprise | **PASS.** Source, publishers et caster sur des connexions neuves. 800 écritures drainées à 20 trames/s en 40,001 s, aucun créneau manqué ni timeout. Les six sorties ont reçu chacune 800/800 trames fraîches, CRC24Q et ordre vérifiés, soit 4 800 réceptions. Aucun nouveau rejet, abandon ou reliquat bloquant. 60/60 réponses HTTPS aux paliers de un, deux et trois clients. |
| Restauration | **PASS.** Application normale `c679b274…` vérifiée en ROM, configuration logique et identités privées identiques à leur sauvegarde. HTTPS épinglé, flux NTRIP actif et démarrage radio vérifiés après arrêt du conteneur. Journal désarmé. Aucune erreur de nettoyage. |

Pendant les sondes HTTPS de la reprise, le minimum échantillonné de SRAM libre
était de 179 015 B (174,8 Kio), avec 77 824 B (76 Kio) de bloc contigu. Le minimum
historique SDK est resté à 119 020 B. La cible de 150 Kio est atteinte dans les
échantillons opérationnels de ce scénario isolé. Les gardes restent à 96/32 Kio.
Le p95 des latences RTCM par sortie se situe entre 150 et 173 ms. Le maximum
observé sur l’ensemble des sorties est de 241,3 ms.

Après arrêt de la charge de récupération, le relevé terminal donne 183 227 B
libres en SRAM et 77 824 B de bloc contigu. L’arène garde 902 016 B libres et un
plus grand bloc de 835 584 B. Les propriétaires comptent 2 987 allocations
vivantes pour 108 510 B demandés, contre 332 et 44 790 B après le retrait initial.
Aucun refus supplémentaire n’est observé. La campagne établit la stabilité des
deux relevés précédant la reprise et les marges pendant celle-ci. Le relevé final
seul ne permet pas de trancher sur la stabilité à long terme de la mémoire retenue
après des surcharges répétées.

La phase A Ethernet reste acquise sur ses 50 cycles et 100 transitions, et
l’OOM 64 Kio reste acquis dans son scénario distinct. Le résultat de récupération
ne change pas les FAIL de surcharge anciens ou actuels, ni le verdict incomplet
du premier retrait. La saturation TCP à 100 trames/s, la rétention mémoire sur
des cycles de surcharge répétés, la coexistence UART/radio et les minima continus
de fragmentation restent des limites. Le verdict global Resource Lifecycle
reste **PARTIAL / HARDWARE_REQUIRED**. Un seul banc corrigé exécuté. Aucun rejeu
des 100 transitions, flash, commit ou push.
