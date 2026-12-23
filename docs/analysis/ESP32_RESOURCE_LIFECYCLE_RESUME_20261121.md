# Qualification ESP32 Resource Lifecycle — reprise du 21 novembre 2026

État : **PARTIAL / HARDWARE_REQUIRED**. L'investigation FIFO bornée est exécutée,
mais sa cause précise n'est pas démontrée. **Aucune correction FIFO ni qualification
globale n'est revendiquée.** Le firmware de référence et la configuration utilisateur
ont été restaurés. Ce document complète le [rapport historique](ESP32_RESOURCE_LIFECYCLE.md)
sans modifier ses résultats.

## Référence et état matériel réellement vérifiés

- Branche `perf/esp32-resource-lifecycle`, HEAD
  `dc0de642aa69424501f1f2e30e20dfb169e11a96`, aucun sous-module.
- PR #60 intégrée sur `main` : `dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`.
  Son arbre est identique à HEAD avant instrumentation :
  `50f5e582127b355421cf27658e50580d4ec1b06b`.
  `origin/dev` absent après fetch ; aucune recréation ni réécriture d'historique.
- Waveshare S3 W5500, mode relais NTRIP ; récepteur actuel **UM982**, et non le
  F9P historique. Configuration initiale : UART désactivé, TX43/RX44 à460800 bauds,
  entrée NTRIP et caster activés, cinq publishers désactivés, ESP-NOW activé canal1.
- Identification des deux puces et tailles Flash par maintenance/ROM ; sauvegardes
  privées S3 16Mio et C3 4Mio avec vérification indépendante de la Flash entière.
  Après réénumération, S3 côté hôte `ttyACM1`, C3 `ttyACM0` ; les alias des deux
  conteneurs sont respectivement `ttyACM0` et `ttyACM1`. Ces chemins ne constituent
  pas des identités stables : contrôler les by-id avant toute reprise.
- Application S3 initiale **et restaurée**, SHA256
  `c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`.
  Application C3 inchangée :
  `d8a354d155c5056e4eeb86b95bac7d707bd2d6ea85d0643dc1ea6c804f14a743`.
- La confiance TLS du20 novembre ne vérifiait pas le certificat actuellement
  présenté. La nouvelle empreinte a été établie par USB puis comparée au certificat
  Ethernet avant utilisation. Aucun identifiant envoyé avec vérification contournée.

Les difficultés initiales de câble et de réénumération ont été résolues avant les
essais. Les changements temporaires autorisés portent sur l'activation UART puis
la désactivation radio pour isoler le FIFO ; ni les pins/débit/modèle du récepteur,
ni ses commandes de configuration n'ont été modifiés.

## Échecs conservés et portée de l'investigation

**Activation22 historique.** Les trois événements sont des callbacks MAC négatifs
après acceptation de `esp_now_send()`, pas des refus immédiats de l'API. Ticks S3 :
718978,719968,720968ms. Aucun timeout/quarantaine démontré dans cette fenêtre ;
pic de file1/8, aucun abandon. La capture63/66 et la récupération séparée11/11
ne prouvent pas l'état du C3 pendant les deux secondes d'échec. La causalité RF,
C3 ou lifecycle reste indéterminée. Les observations ultérieures de1478 fragments
acquittés ne résolvent pas rétrospectivement cet épisode.

**Reprise actuelle.** Le C3 initialement sans livraison a repris après redémarrage
contrôlé et maintenance OPEN/RUN, sans flash ni écriture d'association :41 trames
CRC-valides. Cela ne démontre pas la cause de son indisponibilité initiale.

L'essai réseau `02` a livré3/3 trames au C3 puis rencontré **FIFO1** au premier
retrait réseau : une seule transition validée, pas100. L'événement a été retiré
18,810ms après le début d'un diagnostic mémoire ; ce n'est pas son horodatage IRQ.
Le premier essai `01` avait échoué avant toute transition sur une collision de noms
entre journaux du banc. Les deux résultats sont conservés.

Un premier A1 avec radio active a été arrêté après quatre contrôles API, **avant
le moindre diagnostic mémoire**, sur quarantaine radio/échecs MAC. Aucun FIFO à ce
stade. Ce résultat est conservé séparément et ne peut être attribué au recensement.
La série isolée ci-dessous utilise l'autorisation explicite d'arrêter la radio.
Les délais de disponibilité réseau au démarrage sont des préconditions, pas des
échecs FIFO ni des sondes réussies. Aucun résultat antérieur n'a été remplacé.

## Instrumentation et traçabilité des deux variantes

Seul fichier de firmware modifié :
`embedded/esp32/components/ug_platform/src/ug_memory_diagnostics.cpp`.
Sept couples monotoniques début/fin et identifiants de cœur sont conservés sur
pile puis imprimés : trois inspections de heaps, compteurs C++, arène réseau,
allocation du scratch externe et recensement des tâches.

`UG_MEMORY_DIAGNOSTIC_TASK_CENSUS` vaut1 par défaut. La variante locale0 omet le
recensement et annonce explicitement cette omission. Elle ne qualifie pas les
marges des piles et n'est pas proposée comme correctif de production.

Arbre source diagnostique immuable : `5d402b235be48c1c2b3dd46034c9a46eee22e7b4`.

| Variante | SHA256 BIN | SHA256 ELF |
| --- | --- | --- |
| Complète A1/A2 | `80904ab0de0654ffeb16f368c01caaab507b47772fc3ead4fa169572c179d590` | `d5b6341fdb77637f0fc22cea826f9e542396ec8d7999a9c3e9ed58b9e7a72064` |
| Sans recensement B | `9e0cbbb51872e8c28ece9384842304ea05d7cd0addb9498722830ded09584bbf` | `b8adf5935132709daec6e1e8534c0561213fc2b454fe4d66dc3e8eb52425c815` |

BIN/ELF/MAP, sdkconfig, désassemblage de la fonction et rapports de vérification
sont conservés hors Git. Le SHA ELF incorporé à chaque BIN correspond au fichier
ELF conservé. Les sdkconfig sont identiques, UART ISR IRAM et allocation Mbed TLS
externe activées. Le désassemblage démontre l'appel `uxTaskGetSystemState` dans A
et son absence dans B. `compile_commands.json`, régénéré après compilation, ne
contient plus le macro du comparateur : **il n'est pas utilisé comme preuve de
cette différence**. L'ELF exact du binaire original installé n'est pas disponible ;
le nouvel ELF normal reconstruit n'est pas présenté comme celui de ce binaire.

Chaque remplacement d'application a utilisé la procédure existante : contrôle de
l'identité, lecture du préfixe courant, contrôle de la configuration persistante,
sauvegarde composée et vérification indépendante du digest de toute la Flash,
écriture/verification de l'application seule à0x20000, puis comparaison exacte
du préfixe protégé avant démarrage. Aucun effacement global ni changement de partitions.
Un seul propriétaire série par carte à chaque étape.

À la clôture de la branche, les horodatages par phase et l’option du comparateur
ont été retirés du diff à intégrer. L’arbre source diagnostique ci-dessus, les
deux variantes et leurs mesures restent conservés. Le recensement des tâches
garde son comportement de production, et le débordement FIFO intermittent
reste sans cause démontrée.

## Comparaison matérielle bornée A/B/A

Protocole fixé avant la série `radio-off-01` :10 contrôles HTTPS status/resources
puis30 commandes mémoire par bloc ; source NTRIP/caster et UM982 réels, radio
arrêtée au démarrage, configuration identique. Stabilisation minimale70s ; A1
a commencé à300s, B à72s, A2 à71s. Ce ne sont pas des rejeux octet-identiques ni
une synchronisation des rafales UART. La période demandée1,137s est dépassée
lorsque les échanges HTTPS prennent plus longtemps ; les durées réelles sont conservées.

| Bloc | FIFO contrôles API | FIFO diagnostics mémoire | Fenêtres hôte mémoire cumulées | Débit UART observé¹ |
| --- | --- | --- | --- | --- |
| A1 complet |0/10 |1/30 |68,102s |797o/s |
| B sans recensement |0/10 |0/30 |67,892s |804o/s |
| A2 complet |0/10 |0/30 |67,909s |852o/s |

¹ A1 :29 fenêtres sans remise à zéro du compteur, après exclusion de la fenêtre
contenant l'invalidation FIFO. Le débit moyen comparable ne prouve pas un profil
de rafales identique. Les460800 bauds sont la capacité de la ligne, pas le débit
moyen des messages. Aucun bloc n'a été répété sélectivement pour obtenir un PASS.
Les fenêtres hôte incluent HTTPS et USB ; ce ne sont pas des durées IRQ.

| Phase, médiane / maximum en µs | A1 | B | A2 |
| --- | --- | --- | --- |
| Heap interne |152 /153 |155 /155 |152 /169 |
| Heap DMA |104 /106 |105 /122 |105 /121 |
| Heap PSRAM |33 /42 |32 /37 |33 /65 |
| Compteurs C++ |14 /17 |14,5 /16 |14,5 /31 |
| Arène réseau |1626,5 /6236 |1621 /2950 |1615 /6315 |
| Scratch tâches |44 /111 |43 /103 |43 /85 |
| Tâches |6429 /8738 |125 /3035² |6397,5 /7587 |

² B mesure un `puts` signalant l'omission, pas un témoin vide. B omet également
les lignes détaillées par tâche : soustraire les temps totaux A/B ne mesure pas
le seul coût du scan. Temps cumulés dans la commande mémoire :0,734/0,406/0,731s.
Aucune durée de section critique exacte n'est directement instrumentée.
Les lectures d’horloge et les lignes supplémentaires modifient elles-mêmes le
profil temporel : ces sondes ne sont pas un témoin non perturbateur du firmware original.

Les minima de mémoire libre observés après les sondes sont respectivement
173347/173459/175207octets internes ; plus grand bloc69632octets dans les trois
blocs ; PSRAM libre minimale7223012/7239420/7231212octets. Minimum historique
interne112056octets, compteur d'allocation échouée0. Dans les blocs complets,
15 tâches recensées, plus faible marge rapportée224octets ; aucun HWM mesuré
pour B. Saturation ring, erreurs de ligne, file d'événements et lecture restent
à0. Ces résultats **radio arrêtée** ne qualifient pas la coexistence radio active.

## Interprétation du FIFO : reproduction, attribution indéterminée

Dans A1, sonde mémoire index4 : FIFO0→1 et compteur d'octets285324→806 après
invalidation/reprise. Retrait de l'événement à358029857µs, début commande358015299µs,
scan des tâches358022432→358027649µs. Le retrait survient donc14,558ms après le
début de la commande et2,208ms après la fin du scan. **Il ne date pas l'instant
du débordement matériel.** A2 reproduit un coût de scan similaire sans événement.

Le SDK6.1 `FreeRTOS-Kernel/tasks.c:2970–3037` garde `xKernelLock` pendant le
parcours des listes ; `vTaskGetInfo` appelle le scan octet par octet de la zone
inutilisée des piles (`prvTaskCheckFreeStackSpace:4807–4819`). Les sections critiques
multicœurs masquent les interruptions locales, y compris une ISR résidente IRAM.
Le temps chronométré inclut aussi attente du verrou, préemption et épilogue : il
ne peut être assimilé entièrement au temps masqué. `NetworkArenaMemory()` utilise
également une inspection TLSF sous verrou, avec pointes mesurées supérieures à6ms.

`SOC_UART_FIFO_LEN` vaut128octets sur S3. À460800 bauds en8N1, un FIFO vide reçoit
128octets en **2,778ms théoriques à débit continu**. L'occupation initiale et les
arrivées pendant le scan ne sont pas mesurées. Cette comparaison rend le mécanisme
plausible ; elle n'en démontre pas la causalité.

Conclusion revue indépendamment par Astra, en lecture seule : **1/60 avec scan,
0/30 sans scan,0/30 contrôles** établissent une reproduction intermittente et le
coût du diagnostic, pas une correction par suppression du recensement. Le volume
USB, les autres inspections et le rythme instantané des arrivées restent des
facteurs non isolés. Aucun changement de buffers, seuils, IRAM ou moteur GNSS.

## Restauration et état final vérifiés

- Application originale `c679b274…` restaurée et vérifiée, non une reconstruction
  seulement équivalente. Démarrage sur source `dfb158e…`, `modified=false`.
- Dernière configuration persistante sélectionnée par génération et CRC identique
  au JSON initial complet : mode relais, UART désactivé, réseau et ESP-NOW activés
  comme à l'origine. MAC, clés, canal, paramètres du récepteur et identifiants préservés.
- Blobs NVS `ug_identity/https` et `ug_auth/password` identiques à ceux de la
  sauvegarde initiale ; namespace `ug_tls` absent avant et après. Le premier
  vérificateur supposant ce namespace présent a été corrigé, résultat conservé.
  Aucune promesse d'identité octet par octet du journal NVS après restauration logique.
- Empreinte TLS USB identique au certificat privé de référence et HTTPS vérifié
  contre ce certificat. Console HTTPS `ready`, erreur0. Aucun nouveau test de
  saisie du mot de passe revendiqué ; son enregistrement NVS est inchangé.
- NTRIP connecté et flux actif, caster et HTTPS `running`, publishers désactivés.
  ESP-NOW `started`, canal1, hors quarantaine ; dernier échantillon327 trames,
  669 ACK, aucun échec MAC. Ces compteurs ne sont pas une mesure de livraison C3.
- Capture USB C3 distincte : compteur168 avant restauration,603 à l'arrêt,
  soit435 trames CRC-valides supplémentaires. Aucun test de pertes, doublons ou
  latence bout en bout n'est déduit de cette capture passive sans séquences de référence.
- Après restauration :149011octets internes libres, bloc43008, PSRAM libre7220852 ;
  minimum historique du boot83660octets, **inférieur à96Kio**. La marge instantanée
  respecte96/32 ; le minimum historique n'est pas présenté comme conforme à96Kio
  ni comme une mesure de régime permanent. Seuils inchangés.
- Collecteurs arrêtés proprement, deux ports série libres. Aucune source synthétique
  ni banc de transitions laissé actif ; trafic utilisateur normal conservé.

## Validation, limites et reprise

Rejoués :16 tests `test_native_build_contract.py`, formatage clang-format21 du
fichier touché. Les deux builds SDK et leurs vérifications d'objets sont conservés.
Les anciens tests natifs112/ASan/UBSan et309 générateur/CI restent des résultats
antérieurs sur leur baseline, pas de nouvelles suites exécutées sur ce diagnostic.

Aucun100-transitions, annulation header/helper, rafale prolongée ou OOM64Kio final
relancé dans cette investigation restreinte. La qualification globale reste
PARTIAL/HARDWARE_REQUIRED. TODO/ROADMAP et métriques de complétion n'augmentent pas.
Pas de nouveau firmware qualifié, de commit, push ou publication.

Prochaine action discriminante : une courte trace passive UART synchronisée aux
phases du diagnostic, ou une instrumentation bornée en RAM des blocages/IRQ avec
retrait différé, pour connaître la rafale chevauchant réellement le scan. Pas de
`printf` dans l'ISR, pas de nouvelle campagne non synchronisée ni de réduction de
protection pour contourner le défaut. Toute nouvelle écriture exige la vérification
des ports, du binaire installé et de la configuration actuelle.

Les preuves brutes, Flash/NVS, identités, rapports d'installation, BIN/ELF/MAP,
configurations, désassemblages, traces et scripts locaux hachés sont exclusivement
privés. Le checkpoint local pointe leur stockage ; le checkpoint partagé ACTIVE
ne conserve que les décisions, preuves assainies, limites et prochaines étapes.
