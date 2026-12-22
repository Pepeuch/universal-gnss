# Resource Lifecycle — revue de l'instrumentation OOM et protocole contrôlé

Revue finale du **28 novembre 2026**, après la pause du 24 novembre.
**GO_PROTOCOL_REVIEW validé pour l'image `91365772…` uniquement.**
Ce verdict était celui de la revue hors matériel. Le mainteneur a ensuite autorisé
un seul essai, exécuté le même jour. Le [résultat physique](#résultat-physique-du-28-novembre-2026)
a été vérifié sur les archives le 22 décembre. Le chantier global reste
**PARTIAL / HARDWARE_REQUIRED**.

## Référence exacte et conservation des preuves

Dépôt `/workspaces/universal-gnss`, branche `perf/esp32-resource-lifecycle`, HEAD
`dc0de642aa69424501f1f2e30e20dfb169e11a96`, index vide, aucun sous-module.
HEAD et inventaire des modifications correspondent au checkpoint de pause.
Les huit fichiers sélectionnés pour le build et toutes les empreintes archivées
ont été recomparés : aucune différence. Les travaux locaux préexistants sont conservés.
Aucune nouvelle compilation n'était nécessaire pendant cette revue.

| Élément | Identité vérifiée |
| --- | --- |
| Arbre immuable du build | `9003a98e3dc5ad5da9f62b2232675c23fa849056` |
| Application BIN, 1 597 664 octets | `91365772f294fda95841bf7ce9503c02afc9a307630ffa14d5eb22bf7325c160` |
| ELF | `328ec050405a8d1f7d3f1849f25f54c7483cbe8f2381b9fc181ee94d55b33207` |
| MAP | `69af0a081d49942e96f2b9b82ff27b9430cf9337d06e56a7ace8fe298401147d` |
| Table des partitions | `d829e863bbf3cc9e1b177a3c6d8705bf723e5a4af0367dd752ec6a2ff3ab99e7` |
| Bootloader de référence, non destiné à être écrit | `e168deaab4c71add7c89aa20bf3f16c50ff29949a1fa0624587fc8d422716231` |

ESP-IDF 6.1, toolchain `esp-15.2.0_20251204`, GCC 15.2.0. Image SDK officielle
épinglée `espressif/idf@sha256:81893c71bb5e570088901f21def8684c25cd2a9020281bd01b843a7655edb18c`.
Options : `-DUG_NETWORK_ARENA_BYTES=65536 -DUG_NETWORK_ALLOCATION_TEST=1`.
La provenance annonce le HEAD ci-dessus, l'arbre modifié exact et `publishable=false`.
La version UG existante n'est pas modifiée. BIN/ELF/MAP, SDK config, commandes de
compilation, vérification native et inventaire des sources restent archivés en privé.

L'ancien `cde106bb…` et le brouillon `6d57f5ed…` sont préservés séparément.
L'ancien [verdict NO-GO](ESP32_RESOURCE_LIFECYCLE_OOM_BENCH_20261124.md) reste valide
pour `cde106bb…`. Le brouillon ne contient pas toutes les observations finales et
n'est pas une alternative au BIN ci-dessus. Aucun de ces binaires n'est publiable.

## Contrat de l'instrumentation

Le [POD de preuves et son API](../../embedded/esp32/components/ug_network/include/ug_network_oom_diagnostics.hpp)
et son [implémentation](../../embedded/esp32/components/ug_network/src/ug_network_oom_diagnostics.cpp)
sont compilés seulement sous `UG_NETWORK_ALLOCATION_TEST`.

- **Nettoyage :** dans
  [EndpointFailure](../../embedded/esp32/components/ug_services/src/ug_network_cooperative.hpp),
  capture après destruction du client, effacement, libération du bloc et remise
  à `nullptr`, mais avant l'armement du retry inchangé à une seconde. La génération
  amont est prélevée avant `CloseEndpoint`, qui l'invalide. Le marqueur de cause
  distingue le `bad_alloc` du catch réel des autres chemins `ESP_ERR_NO_MEM`.
  Les compteurs owner1 sont copiés sous leur verrou existant, relâché avant celui
  de publication. Aucun nouveau printf, parcours de tas, allocation ou attente
  explicite dans cette capture. Le dernier record et le nombre total sont retenus ;
  plusieurs nettoyages non observés rendent le scénario ambigu, sans sélection favorable.
- **Quiescence :** une requête numérotée est traitée en fin de tour du propriétaire
  réseau, hors de tous les `NetworkAllocationScope` du tour. Il exige la configuration
  explicitement OFF de l'entrée, des cinq publishers et du caster, les sept jobs
  revenus à `kOwner`, le helper inactif et les endpoints fermés sans retrait restant.
  Les tickets du dernier retrait sont mémorisés après l'ACK existant et le reset
  de leur queue. Une republication remet cette preuve à zéro. Les destinations
  jamais exposées ne nécessitent pas de ticket inventé.
- **Intégrité :** les deux parcours sont exécutés par ce même propriétaire, hors
  verrou, avant son prochain tour. Une révision ou une génération réseau changée
  pendant les parcours invalide le résultat. La console ne lance plus de deuxième
  checker dans l'image fault. `state=3` signifie requête terminée ; `sdk=1` et
  `arena=1` restent deux exigences distinctes. Un état `disabled` ne suffit pas.
- **Incarnation :** nonce de boot 64 bits, préfixe ELF, séquences monotones, génération
  de source, révisions, tickets et temps ESP en microsecondes. Le nonce n'est ni
  une clé ni une garantie cryptographique d'unicité. Les lectures hôte encadrantes
  doivent aussi partager une origine de boot compatible via `BootWindow`.
  Aucun temps ESP n'est soustrait directement à un temps hôte.

La quiescence prouvée concerne les propriétaires réseau de l'arène privée. Elle ne
prétend pas arrêter tous les consommateurs SDK de la station. Le parcours SDK utilise
ses propres verrous et ne mesure pas une quantité de mémoire libre permanente.
Les propriétaires normalement retenus après Stop ne sont pas assimilés à des fuites.

## Coût statique et limites de pile

Mesures du build/ELF optimisé conservées, pas nouvelles mesures sur le S3 :

| Indicateur | Référence `cde106…` | Image `91365772…` | Écart |
| --- | ---: | ---: | ---: |
| BIN | 1 593 952 B | 1 597 664 B | +3 712 B |
| DIRAM statique utilisée | 146 876 B | 147 196 B | +320 B de BSS |
| Flash Code | 1 126 660 B | 1 129 164 B | +2 504 B |
| Flash Data | 347 084 B | 348 288 B | +1 204 B |
| IRAM fixe | 16 384 B | 16 384 B | 0 |
| Frame `NetworkLifecycle` | 64 B | 256 B | +192 B |
| Frame `EndpointFailure` | 48 B | 80 B | +32 B |
| Frame `GuardedCooperativeTurn` | 224 B | 224 B | 0 |

Le record occupe 312 B, son verrou 8 B. Les champs par endpoint ajoutent environ
24 B à son allocation PSRAM existante, jusqu'à 168 B pour sept endpoints utilisés.
Le chemin de capture ajoute une frame de 256 B ; la lecture des compteurs en utilise
32 B. Ces frames ne constituent pas une mesure du pic de pile complet. Aucune pile
n'a été diminuée ou déplacée. Le vrai high-water mark et les latences restent à mesurer.

Le delta Flash global inclut l'instrumentation mémoire locale préexistante conservée
pour le build ; il n'est pas attribué exclusivement aux nouveaux hooks. Aucun nouveau
tampon DMA, mais DRAM et mémoire compatible DMA se recouvrent : les 320 B ne sont pas
un coût à compter deux fois, et l'absence de perte DMA libre n'a pas été mesurée.
Sans le macro fault, la nouvelle unité n'a aucun symbole défini ni section text/data/bss
utile ; l'objet hôte comporte seulement ses métadonnées de compilateur.
La comparaison des sdkconfig, bootloader et partitions avec l'ancien diagnostic est
identique. L'arène, les seuils 96/32 et 48/16 Kio, le moteur GNSS et les protocoles
ne sont pas modifiés. Les durées de capture/check ont des bornes enregistrées, mais
aucun gain ni coût temporel physique n'est déclaré avant essai.

## Revue et validation hors matériel

Preuves du 24 novembre réutilisées, sans relance ni nouveau build :
113 tests natifs ASan/UBSan PASS ; 141 tests Python PASS ; build SDK, vérification
native, BIN/ELF/MAP et désassemblage PASS. Les tests du vrai code coopératif couvrent
la capture après free/null et avant retry, le catch, les jobs/helper, l'ACK manquant,
la course de configuration, le checker one-shot et les réponses anciennes.
L'échec initial de découverte Python par l'interpréteur non provisionné est conservé ;
la suite correctement provisionnée a ensuite réussi, sans affaiblissement de test.

La revue finale et Astra ont relevé quatre conditions hôte incomplètes : une autre
connexion pouvait être ignorée dans la restitution du pulse, le contrôle initial
n'était pas consommé, la révision finale n'était pas liée à l'ACK OFF et un masque
`exposed=0` pouvait dispenser du retrait du caster pourtant utilisé.
Ces écarts sont corrigés uniquement dans
[resource_oom_bench.py](../../embedded/esp32/native/tools/resource_oom_bench.py) et ses
[tests](../../embedded/esp32/native/tests/test_resource_oom_bench.py), sans changer
l'image. **39 tests ciblés PASS le 28 novembre**, dont les trois nouveaux cas avec
leurs sous-cas négatifs. Les anciennes preuves 113/141 restent étiquetées sur leur
baseline ; la suite Python complète n'a pas été présentée comme rejouée aujourd'hui.
Formatage clang-format-21 explicite, syntaxe Python et `git diff --check` : PASS.

Le gate d'artefacts donne `GO_PROTOCOL_REVIEW` pour l'image exacte et `NO-GO` pour
`cde106…`. Ses deux chemins sont hors matériel, sans adaptateur série/flash.
Un retour du scénario simulé n'est jamais `hardware_qualified=true`.
Il n'existe pas de nouveau lanceur matériel automatique qualifié dans cette reprise.

## Protocole approuvé pour l’essai du 28 novembre

Un seul essai mémoire isolé, étiquette unique, sans toucher au C3 ni émettre de RTCM
radio. Les opérations et changements temporaires ci-dessous nécessitent l'accord
matériel du mainteneur. Cette procédure est conservée telle que revue avant
l’exécution. Les préconditions ont été vérifiées de nouveau sur les cartes.

1. **Préflight et retour préparé.** Identifier USB stable et efuse S3, configuration
   et application réellement installées ; libérer tous les propriétaires série.
   Sauvegarder l'état courant complet en privé, vérifier son digest et sa relecture,
   les partitions/OTA, le JSON persistant, l'identité TLS/auth et l'association.
   Préparer un retour sur cette référence actuelle. Si elle diffère de la référence
   archivée `c679b274…`, arrêter pour réviser le plan, sans restaurer un ancien état.
   Vérifier les empreintes exactes du candidat et du retour, pas seulement le SHA Git.
2. **Armer la restauration avant mutation.** Journal durable privé
   `restore_required=true`. Ne jamais lancer les anciens scripts codant en dur un
   conteneur ou ACM0. Radio arrêtée, sorties externes non liées au banc arrêtées,
   entrée GNSS non impliquée et source synthétique isolée : toute modification
   temporaire doit être explicitement autorisée et les réglages originaux préservés.
   Si UART est actif alors que le protocole préparé le suppose désactivé, demander
   cette autorisation ou arrêter ; ne pas reconfigurer l'UM982/F9P pour ce banc.
3. **Installation application seule.** Générer `prepare_update.plan` depuis la
   sauvegarde fraîche et vérifier l'application courante et le préfixe protégé.
   Le modèle hors matériel donne un slot à `0x20000`, jamais un offset imposé contre
   la table réelle. Écrire seulement les 1 597 664 B du BIN approuvé, relire/vérifier
   l'application et le préfixe, redémarrer puis constater la nouvelle identité.
   Aucun erase global, bootloader, table, OTA ou NVS brute à écrire.
4. **Intégrité initiale et baseline.** Tous endpoints NTRIP explicitement OFF.
   Envoyer `memory oom-check`, enregistrer l'ACK accepté et sa révision, lire
   `memory oom` jusqu'à cette même requête complète : OFF/helper idle, sept jobs,
   endpoints fermés, tickets nécessaires, `stable=1 sdk=1 arena=1`. Détecter toute
   modification de révision/lien. Seulement à cette frontière quiescente, relever
   les compteurs allocateur owner1 actuels avec `memory` pour `refusals_before`,
   et les marges mémoire/piles. Cette commande ne lance plus le checker fault.
   Conserver le baseline `before`, son request ID, sa révision et la fenêtre hôte.
5. **Injection unique bornée.** Démarrer la fixture privée `--oom-ledger` en pause,
   `run_id` neuf et ACK de commande zéro. Activer seulement l'entrée NTRIP synthétique
   et le caster, enregistrer leur révision d'ACK et le compteur de connexion initial.
   Émettre 20 trames/s, payload 256 B, pendant au plus 45 s. Ne pas garder de client
   caster non lu pendant le remplissage. Lire uniquement la trace neuve et `memory oom`,
   pas un recensement global. Dès le premier record neuf de nettoyage, demander la
   pause source avec un ID neuf ; conserver chaque tentative et tout échec.
   Exiger un seul nouveau cleanup du catch d'entrée, génération non nulle, révision
   d'entrée exacte, refus privé augmenté, `owner_released=1 live=0 bytes=0`, horodatages
   cohérents et aucun échec SDK, reboot, terminate ou watchdog nouveau.
6. **Reprise sans sélection de trames.** Après reconnexion amont nouvelle, fermer
   l'ancienne socket aval éventuelle et ouvrir un nouveau caster authentifié.
   Source en pause acquittée, sauvegarder indépendamment le snapshot complet et son
   curseur de journal. Reprendre 20 trames/s pendant 2 s, puis pauser avec un autre
   ID et attendre l'ACK drainé. `pulse_ledger` exige le préfixe antérieur intact et
   le même boot hôte/run/compteur de connexions. Passer **tout le suffixe** à `delivery` :
   chaque tentative doit être sur cette nouvelle connexion et `drained`, sans ambiguïté,
   trou, doublon, réordonnancement, CRC invalide ou reliquat. Le collecteur aval doit
   fonctionner pendant le pulse ; continuer au plus 5 s après la pause. Un simple
   compteur, un timestamp seul ou un sous-ensemble favorable ne valide pas la reprise.
7. **Retraits et contrôle final.** Arrêter le pulse, fermer le client puis mettre
   les endpoints explicitement OFF, en conservant leur nouvelle révision d'ACK.
   Envoyer une nouvelle requête `memory oom-check` ; lire son résultat et les six
   tickets. Exiger notamment le caster6 exposé et son dernier retrait acquitté.
   `verify_instrumented_oom` reçoit les trois observations hôte, l'ELF attendu,
   les request IDs initial/final et révisions exactes initiale/entrée/finale.
   Il refuse un deuxième OOM, un vieux résultat, un changement d'incarnation ou
   de révision, un retrait manquant ou un des deux checks non vert. Surveiller les
   fautes jusqu'au terme, puis relever les marges quiescentes. Les seuils restent
   96/32 et 48/16 Kio ; aucun minimum historique défavorable n'est ignoré.
8. **Restauration indépendante du verdict.** Stopper source, clients, fixture et
   collecteurs ; constater les retraits ou consigner leur échec. Gardes d'identité,
   exclusivité et compatibilité avant de remettre l'application normale courante
   puis vérifier son digest. Réactiver la configuration utilisateur seulement après
   ce retour vérifié. Comparer JSON logique et blobs auth/TLS/association aux références
   fraîches, sans imposer l'identité octet pour octet du journal NVS. Vérifier HTTPS
   avec le certificat conservé, NTRIP/radio selon leur activation initiale et les
   paramètres GNSS inchangés, puis libérer les ports. Maintenir l'obligation de
   restauration si une seule vérification manque ; préserver l'erreur principale.

Budgets absolus : fixture 8 s, connexion 15 s, injection 45 s, reconnexion 12 s,
en-tête caster 4 s, collecte finale 5 s, demande d'intégrité initiale/finale 15 s
chacune, arrêt de fixture 10 s. Les étapes de restauration reçoivent chacune un
délai de 120 s à respecter. La sauvegarde complète préalable peut prendre davantage :
prévoir son budget séparé de 900 s, avant toute mutation. Ces budgets sont des limites
de protocole, pas des mesures de performance ni des motifs de relance jusqu'au PASS.
Tout dépassement conserve le résultat FAIL/NON QUALIFIÉ et engage la restauration.

Une perte du poste, SIGKILL ou coupure électrique n'exécute pas `finally`. L'écriture
application seule n'est pas atomique en cas de coupure : le plan indique
`power_loss_atomic=false`. À la reprise, journal armé => restauration seule après
nouvelle identification et lecture de l'état réel. Si la carte, le backup, la table
ou l'application partiellement écrite ne permettent plus les gardes prévues, arrêt
et décision opérateur, sans effacement ni restauration aveugle. Le journal simulé
ne constitue pas une garantie de restauration physique automatique.

## Résultat physique du 28 novembre 2026

**PASS pour le scénario OOM 64 Kio isolé et sa restauration.** Le 22 décembre,
la consolidation hors matériel a vérifié les SHA-256 du BIN autorisé et du retour,
le digest de la sauvegarde de 16 Mio, les vérifications Flash et les préfixes
protégés avant/après les deux écritures d’application. Le banc a tourné sur le
Waveshare ESP32-S3 W5500 (révision 0.2, Flash 16 Mio), hôte Linux x86_64
`7.0.0-43-generic`, liaison USB Serial/JTAG pour la maintenance et Ethernet isolé
logiquement des destinations utilisateur par la configuration du banc. Le C3
n’a fait l’objet d’aucune intervention. L’UART GNSS et ESP-NOW étaient désactivés.
Le premier préflight a échoué à l’ouverture du port USB, qui a placé le S3 en mode
ROM sans acquitter le premier patch. Le retour sur l’application et la configuration
initiales a été vérifié avant de reprendre avec les niveaux USB préservés et une
commande en lecture seule sur le même descripteur. Ce préflight n’a injecté aucune
trame. Le scénario physique n’a été exécuté qu’une fois.

| Critère | Verdict et preuve |
| --- | --- |
| Intégrité initiale | **PASS.** Requête 1, révision 1, sept jobs rendus, helper inactif, contrôles SDK et TLSF verts en 598 µs. |
| Refus privé réel | **PASS.** Compteur de l’arène 0 → 1, aucun nouveau refus SDK. |
| Catch attendu | **PASS.** Un seul `bad_alloc` dans le chemin d’entrée pendant la révision 2, sur la même incarnation du firmware. |
| Libération avant retry | **PASS.** Événement 4, `owner_released=1`, 0 allocation et 0 octet demandés pour le propriétaire nettoyé. Chemin de nettoyage instrumenté en 13,957 ms. |
| Nouvelle connexion et pulse complet | **PASS.** Nouvelle connexion amont et nouveau client caster. 43/43 trames du journal complet, CRC24Q vérifié par le collecteur, séquences contiguës, sans doublon ni reliquat. Aucun timeout d’écriture ni créneau source manqué pendant le pulse. |
| Retraits et quiescence | **PASS.** Révision OFF 3, sept jobs rendus et endpoints fermés, helper inactif. Caster exposé, ticket de retrait 2 acquitté 2. |
| Intégrité finale | **PASS.** Requête 5 sur la même incarnation et la même révision OFF avant/après le contrôle. SDK et TLSF verts en 989 µs. |

Le pulse était demandé à 20 trames/s pendant 2 s. Les 43 trames effectivement
émises couvrent 2,090 s entre la première et la dernière émission. La comparaison
porte sur le suffixe complet entre deux pauses acquittées. La latence hôte entre
l’émission et la réception de chaque trame est de 12,61 ms en médiane,
15,57 ms au p95 et 259,01 ms au maximum. Cette fenêtre courte ne remplace pas
la fenêtre de récupération de 40 s après surcharge, qui reste à qualifier.

| Mesure (octets) | Quiescence initiale | Quiescence finale |
| --- | ---: | ---: |
| SRAM interne libre | 185 499 | 184 591 |
| SRAM interne, minimum historique SDK | 118 828 | 118 828 |
| Plus grand bloc interne échantillonné | 77 824 | 77 824 |
| DMA libre / minimum historique / plus grand bloc | 177 711 / 111 040 / 77 824 | 176 803 / 111 040 / 77 824 |
| PSRAM libre / minimum historique / plus grand bloc | 8 260 064 / 8 206 148 / 8 257 536 | 8 250 624 / 8 206 148 / 8 126 464 |
| Arène privée libre / minimum historique / plus grand bloc | 64 564 / 64 564 / 63 488 | 47 612 / 18 988 / 40 960 |
| Marge de pile console / Web | 13 548 / 18 872 | 9 084 / 18 872 |

Les marges de pile sont les minima des tâches encore présentes aux instantanés.
Le plus petit relevé d’une tâche anonyme est de 224 octets aux deux bornes. Le
recensement complet, exécuté aux bornes quiescentes, a pris 6,310 et 5,872 ms.
Les mesures DMA et internes se recouvrent, et l’arène est incluse dans l’usage
PSRAM. Le minimum SDK depuis le démarrage et le plus grand bloc échantillonné
sont deux indicateurs différents. Le minimum du bloc contigu pendant le pulse
reste inconnu.

Le propriétaire relancé retient 182 allocations et 13 734 octets demandés après
l’arrêt ordinaire. Le nettoyage à zéro avant retry est prouvé. L’écart d’arène
libre de 16 952 octets entre les deux bornes, après un seul cycle, ne suffit pas
pour conclure à une fuite ou à son absence. Le bilan statique de cette image
(147 196 octets de DIRAM, dont 320 octets de plus que l’ancien diagnostic) est
indépendant des relevés de tas et ne se transpose pas au profil normal.

**Restauration PASS.** Application normale exacte `c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`
vérifiée en Flash. La configuration logique complète relue et les blobs privés
d’identité sont identiques aux références. HTTPS avec certificat conservé, flux
NTRIP et redémarrage ESP-NOW conformes à l’état initial. Source synthétique
arrêtée, ports libres au contrôle de fin, journal `RESTORED`,
`restore_required=false`, aucune erreur de restauration. Le redémarrage de la
radio ne qualifie pas la livraison RTCM au C3.

La relecture a réutilisé le parseur des traces brutes de la console, le validateur
OOM et la comparaison exacte du journal d’émission aux trames CRC-validées
archivées. Les preuves binaires, les fichiers de configuration et les logs bruts
restent privés. Les 113 tests natifs, 141 tests Python et 39 tests ciblés historiques
sont conservés sans rejeu. Le NO-GO de `cde106…` et les résultats antérieurs
[100 transitions et rafale FAIL](ESP32_RESOURCE_LIFECYCLE_QUALIFICATION_20261121.md)
restent attachés à leurs essais respectifs. La [qualification SRAM/PSRAM restante](ESP32_RESOURCE_LIFECYCLE_MEMORY_PROTOCOL.md)
porte sur l’application normale et attend une autorisation distincte.

## Clôture de la branche

Le BIN physique `91365772…` conserve sa propre provenance, y compris les sondes
locales FIFO utilisées au moment de sa compilation. Le diff à intégrer retire
ces sondes et conserve les hooks OOM derrière `UG_NETWORK_ALLOCATION_TEST`.
Ce macro est absent de la recette normale et des workflows de publication.
Le chemin normal conserve le diagnostic mémoire standard et l’arène privée de
1 Mio. Les commandes `memory oom` et `memory oom-check`, le registre et les
hooks de retrait sont réservés au build de faute. Un build S3 Gateway HTTPS
avec GNSS local, compilé sous ESP-IDF 6.1 avec les dépendances épinglées et le
réseau désactivé, a confirmé la présence de `PrintMemoryDiagnostics()` et
l’absence des symboles et chaînes OOM ainsi que des traces du comparateur FIFO
dans l’ELF. La preuve matérielle reste attachée à l’image archivée.

La [récupération à 20 trames/s](ESP32_RESOURCE_LIFECYCLE_TCP_RECOVERY.md#résultat-unique-avec-le-banc-corrigé)
a depuis réussi sur l’application normale.
