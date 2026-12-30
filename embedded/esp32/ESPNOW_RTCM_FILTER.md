# Filtre RTCM indépendant de la sortie ESP-NOW

État : **PARTIAL / HARDWARE_REQUIRED hors périmètre A–E**, sur
`feat/espnow-rtcm-filter`, issue de `origin/main` à `1548a94`.
La phase logicielle initiale n’avait effectué aucun flash. Les [essais réels A–E du
30 décembre](ESPNOW_RTCM_FILTER_FIELD_20261230.md) passent dans le périmètre S3 relais
NTRIP → C3 USB ; les autres contextes physiques restent non qualifiés. Les résultats
SRAM/PSRAM historiques restent inchangés.

## Configuration et édition

Le S3 Gateway possède une politique radio persistante indépendante des filtres
NTRIP. Dans l’onglet Réseau, la WebUI sépare les **groupes MSM liés**, leur
cadence commune et les règles des **autres types RTCM**. Elle affiche le dernier
groupe lié observé à cadence positive et la politique demandée/appliquée.

Exemple de patch authentifié `/api/config` :

```json
{"radio":{"filter_enabled":true,"msm_enabled":true,"msm_interval_s":2,"rtcm_messages":"1006(10),1033(30),1230(10)"}}
```

- `filter_enabled` : absent ou `false`, transmission transparente historique ;
  aucun regroupement et aucune nouvelle allocation du tampon radio.
- `msm_enabled` : absent ou `true`, autorise les observations MSM.
  `false` filtre toutes les observations MSM, indépendamment des autres types.
- `msm_interval_s` : entier 0…86400, cadence minimale commune entre chaînes
  admises. 0 transmet chaque trame MSM disponible, sans attendre une fin de chaîne.
- `rtcm_messages` : moteur `ug_rtcm_rules` existant, au plus 32 règles et
  512 caractères ; `type(intervalle_s)` ou `type`. Vide, tous les types non-MSM
  sont admis. Une liste non vide filtre les types absents. Les intervalles ne sont
  consommés qu’après admission dans la file radio.

Les champs sont optionnels dans le schéma existant et conservés dans les deux
banques NVS, y compris pour le retour à la configuration précédente. Leur édition
seule ne demande ni nouvel appairage ni redémarrage. L’application au flux se fait
par le propriétaire du routeur, au prochain appel de la destination radio ; un
changement de politique invalide le groupe en attente. La révision appliquée reste
visible dans `/api/status`. Un changement d’un autre réglage sans changement de
politique ne réinitialise pas la cadence.
Le remplacement d’une source réinitialise les décisions MSM, les intervalles
non-MSM et l’affichage du dernier groupe observé.

Le filtre à tampon PSRAM est réservé au S3 Gateway pris en charge. L’activation
est refusée pour le C3 Relay ; les C3 Rover USB/UART conservent le protocole et le
chemin de réception existants. Les filtres NTRIP gardent leurs propres instances,
leurs listes et leurs horloges ; aucune nouvelle politique MSM ne leur est imposée.

## Contrat MSM : groupes et cadence commune

Les MSM1 à MSM7 des familles 107x…113x sont des observations. Leur indicateur
Multiple Message (MMI) relie les messages successifs d’une même chaîne ; le dernier
porte MMI=0. Une chaîne peut contenir plusieurs constellations ou plusieurs
fragments d’un même type. Le filtre lit uniquement l’en-tête commun : type,
station, époque brute par constellation, MMI et IODS. Il ne modifie aucun octet,
aucun CRC, aucun en-tête MSM et ne convertit pas MSM4/MSM7.

Pour une cadence positive, toute la chaîne observée est soit admise, soit
volontairement filtrée. Les types présents dans la dernière chaîne terminée sont
affichés ensemble, par exemple **1077 + 1087 + 1097 + 1127**, avec la cadence commune.
Une admission répétée dans les 300 ms pour la même époque et une constellation
commune à la chaîne précédente réutilise sa décision, sans prolonger cette fenêtre.
Un nombre d’époque identique après expiration est une nouvelle observation ; une
décision ancienne ne survit pas indéfiniment à une pause ou à un retour de compteur.
Les époques brutes GPS,
GLONASS, Galileo, BeiDou, etc. ne sont jamais comparées entre systèmes GNSS.

Une sélection individuelle de ces identifiants dans `rtcm_messages` est refusée
par l’API, même si les intervalles sont égaux. Des intervalles différents entre
messages liés pourraient retirer une partie des observations et rendre le flux
inutilisable ; une sélection excluant une constellation pourrait faire rejeter
presque toutes les chaînes. Cette version propose donc une seule cadence pour
tous les groupes MSM, et non une liste de cadences par constellation ou variante.
Une cadence positive peut supprimer simultanément les observations des quatre
constellations ; l’opérateur doit qualifier l’effet sur le récepteur et le RTK.

À l’activation ou après invalidation, la fin de chaîne suivante sert uniquement à
se resynchroniser. Une station, incarnation/source, IODS ou époque incohérente
dans une même constellation fait abandonner toute la chaîne en attente, puis
attendre une nouvelle fin. Une chaîne sans fin, trop longue ou expirée est aussi
abandonnée. Le filtre ne reconstruit pas les trames manquantes : une fin MMI=0
ne prouve pas qu’aucune observation n’a déjà été perdue en amont.

Les autres types RTCM restent immédiatement soumis à leurs propres règles, même
pendant une attente ou un abandon MSM. Ils peuvent donc précéder les observations
MSM retardées de la même fenêtre. L’ordre interne des trames d’une chaîne MSM
admise et les octets de chaque trame sont conservés.

## Mémoire, durée et admission avant fragmentation

Un objet de taille fixe, limité par `static_assert` à **12 288 octets**, contient
au plus **huit trames RTCM complètes** et l’état de décision. Il est alloué une
seule fois en PSRAM, lors de la première activation, puis conservé jusqu’au
redémarrage. Pas de repli SRAM, réallocation par trame, file supplémentaire ni
nouvelle tâche. En cas d’échec de cette allocation, la destination refuse
l’admission et publie `allocation_failed`, sans boucle de nouvelles allocations.
La désactivation restaure le chemin transparent mais conserve le bloc déjà alloué.

Une chaîne a une échéance de **300 ms** depuis sa première mise en tampon.
L’expiration est vérifiée avant tout ajout/admission et à chaque boucle du routeur
(attente ordinaire de 5 ms, sous réserve de l’ordonnanceur). Les octets utilisés
sont effacés à la vidange, à l’expiration et à l’invalidation. Aucune chaîne expirée
n’est envoyée après reprise du routeur. Les horodatages de réception restent ceux
des trames d’origine ; la fraîcheur radio existante de 1 000 ms n’est pas renouvelée.

L’admission vérifie la capacité de la file radio existante de huit places sous
son verrou : toute la chaîne entre, ou aucune de ses trames n’entre. Les
diagnostics existants de durée du verrou couvrent également cette admission par
lot. La fragmentation vient ensuite, avec le format existant de **220 octets par
paquet**, inférieur à 250. L’admission atomique ne garantit pas la livraison RF
atomique : un échec d’émission ou une perte radio ultérieure reste possible.

## Compteurs et limites d’interprétation

`/api/status.espnow.filter` et la WebUI distinguent les compteurs en trames :
ils sont cumulés depuis la première activation, sans remise à zéro lors d’un
changement de politique. Le chemin transparent n’alimente pas ces compteurs ;
les compteurs radio existants continuent de décrire son activité.

| Champs | Signification |
| --- | --- |
| `filtered_type`, `filtered_interval`, `filtered_msm` | Filtrage volontaire ; n’incrémente pas les erreurs radio ni `destination_dropped` |
| `incomplete`, `incoherent`, `overflow`, `invalidated` | Abandon de chaîne, resynchronisation ou invalidation ; distinct du filtrage volontaire |
| `invalid` | Trame invalide, périmée ou horodatage incohérent |
| `admission_failed` | Refus du destinataire radio ; distinct des erreurs d’émission |
| `admitted` | Trames admises, sans promesse de réception par le rover |
| `held`, `peak`, `psram_bytes`, `allocation_failed` | Occupation courante/pic, allocation réelle et échec d’allocation |

Les compteurs existants `dropped`, `tx_failures` et `mac_ack_packets` conservent
leurs sens. Un ACK MAC n’est pas une preuve de réassemblage, de réception GNSS ou
de RTK. Une perte de file et un abandon de filtre ne doivent pas être interprétés
comme une perte RF mesurée ; certaines catégories d’erreurs peuvent se recouper.
Une continuation de la même époque abandonnée après un refus d’admission est
comptée comme observation incomplète, sans gonfler le filtrage volontaire.

## Capture préalable et preuve logicielle

Capture utilisateur `20261120_230605_c3.rtcm3`, SHA-256
`7162b5c95da17b27173e0a433e5250c508494cca2c5ce67f1f01da4a1bb969b0` :
138 087 octets, 885 trames CRC24Q valides. MSM7 : 185 × 1077, 287 × 1087,
166 × 1097, 174 × 1127 ; 73 autres trames. Le CSV associé concorde sur l’ordre,
le type et la taille des 885 trames valides.

L’analyse préalable trouve 174 chaînes observées terminées, dont 146 avec les
quatre types MSM7, et 114 ruptures de cohérence. Le maximum observé est quatre
trames / 754 octets. Exclure 1087 rejetterait 173 de ces 174 chaînes, emportant
484 autres trames MSM liées. Les durées de réception CSV atteignent 252 ms ;
15 chaînes dépassent 200 ms, d’où l’échéance retenue de 300 ms.

Cette capture est une **sortie C3 après transmission ESP-NOW**, potentiellement
incomplète du fait des pertes historiques. Elle ne constitue pas une référence
exhaustive du flux de la base ni une mesure de sa cadence d’entrée. Les captures
brutes restent hors Git. `tools/analyze_msm_chains.py` produit seulement des
agrégats et empreintes, sans coordonnées ni octets bruts. Les petites fixtures
RTCM historiques ont des en-têtes MSM tronqués ; les tests ajoutent des chaînes
synthétiques avec les champs communs nécessaires.

Les tests logiciels couvrent les groupes multi-constellations, répétitions,
incohérences/source/configuration, saturation/expiration, admission par lot,
persistance/retour arrière, WebUI et absence d’allocations répétées. Le rejeu
vérifie l’identité octet par octet des 885 trames en mode désactivé et avec filtre
activé sans décimation. Son horloge de réception synthétique ne constitue pas
une nouvelle qualification radio.

## Bilan logiciel et mémoire du 24 décembre 2026

Arbre de validation `3e50b2720587d1ef5857dcfa066a85ed875bdfb4`, basé sur
`1548a94` ; sources non commitées lors de cette validation. Les additions
ultérieures portent sur la documentation et un test ciblé du mécanisme Undo
existant ; les sources de production sont identiques à cet arbre. SDK 6.1 et image par digest du
manifeste existant, exécution comme utilisateur normal, aucun périphérique monté,
réseau déconnecté pendant les tests et les constructions.

| Validation | Résultat |
| --- | --- |
| Tests natifs ASan/UBSan | 117/117 PASS, dont routage, NTRIP indépendant, persistance, allocation et MSM |
| WebUI QuickJS | 25/25 PASS, dont groupes/cadence, édition sans appairage et maintien de l’éditeur C3 |
| Outils de capture | 10/10 PASS, dont chaînes synthétiques et domaines d’époque GNSS distincts |
| Rejeu terrain | 885/885 trames identiques en mode transparent et en mode activé sans décimation |
| Formatage / syntaxe | clang-format-21, syntaxe Python et `git diff --check` PASS |

Chaque variante ci-dessous passe `build`, `verify` et la reconstruction
indépendante avec comparaison des quatre images binaires. Les S3 passent aussi la
suite hôte isolée du script CI ; HTTPS passe le test TLS/NVS en émulation S3.

| Variante | Application (octets) | Résultat |
| --- | ---: | --- |
| S3 Gateway HTTPS | 1 600 512 | PASS |
| S3 Gateway HTTP | 1 584 576 | PASS |
| C3 Rover USB | 704 384 | PASS |
| C3 Rover UART, TX GPIO4 / 115200 | 704 416 | PASS |

Le DWARF et les symboles de l’ELF S3 donnent **9 752 octets** pour
`RadioRtcmFilter`, **120 octets** pour le snapshot de diagnostics et **8 octets**
pour le contrôle `BootPayload`, soit **128 octets d’état statique interne**
propres au filtre. L’objet PSRAM reste sous la borne de 12 288 octets. La
configuration ajoute des champs et une chaîne bornée à 512 caractères aux
snapshots de réglages existants ; les descripteurs du lot utilisent 96 octets
temporaires sur la pile S3. Aucune nouvelle pile de tâche ni file n’est créée.
Le test du wrapper vérifie une seule allocation PSRAM et aucune allocation C++
supplémentaire sur 1 000 appels, ainsi que l’échec sans repli/réessai. La taille
hôte de l’objet est de 9 824 octets, distincte de la taille Xtensa.

Ces mesures de structure et de binaire ne mesurent pas la mémoire libre, le plus
grand bloc ni le pic de pile sur matériel actif. Les gardes et leurs critères
historiques sont conservés ; aucune nouvelle qualification SRAM/PSRAM n’est conclue.

La comparaison entrée S3 / sortie C3, les règles non-MSM, la persistance et les
gardes échantillonnées sont couvertes par le rapport A–E. RTK sur récepteur,
source GNSS locale, limites de charge et coexistence complète restent des scopes
distincts, soumis à autorisation. Aucune qualification historique n’est clôturée.

Le contrôle complémentaire du C3 Relay, hors des quatre variantes du catalogue,
rencontre déjà sur `origin/main` un dépassement de partition applicative :
`0x143750` octets pour une partition de `0x140000`. Le candidat final compile
et se lie aussi, puis dépasse cette partition (`0x1449d0`, soit 18 896 octets de
dépassement contre 14 160 sur main). Ce défaut préexistant
reste ouvert ; ni les partitions ni les validations ne sont modifiées pour le masquer.

## Clôture et ancien réglage Undo du banc

Le rétablissement des paramètres opérateur après A–E a créé la génération 219 ;
la génération précédente 218 pointe encore vers le proxy arrêté. Ne pas utiliser
Undo pour nettoyer cet historique : cela réactiverait le réglage temporaire.

Il n’existe pas d’API pour oublier uniquement la banque précédente. Le mécanisme
existant offre toutefois une neutralisation logique : un patch authentifié vide
`{}` sur `/api/config`. `PatchConfiguration` clone l’état actif sous son verrou
écrivain ; `SettingsStore::Save` l’enregistre dans l’autre banque et vérifie sa
relecture avant publication. Les valeurs actives, secrets et association radio
compris, sont conservées. La révision et la génération avancent ; la banque
précédente contient alors les mêmes paramètres et Undo devient sans effet sur
leurs valeurs. Le bouton reste disponible. Cette opération peut provoquer une
reconnexion NTRIP à cause de la nouvelle révision ; ce n’est ni une suppression
physique des anciennes données NVS, ni une restauration du binaire précédent.

Procédure opérateur, sans réécriture brute de NVS ni redémarrage :

1. Utiliser une session administrateur non restreinte sur le HTTPS habituel,
   avec vérification de chaîne et de nom. Prévoir une interruption NTRIP possible
   et éviter toute édition concurrente par un autre administrateur.
2. Lire `/api/config/history` et les paramètres actifs ; confirmer que la banque
   précédente est bien celle à neutraliser et que l’enregistrement est autorisé.
3. Envoyer **uniquement `{}`** à `/api/config`, une fois. Ne pas réenvoyer la
   configuration expurgée obtenue par GET : cela ne prouverait pas la préservation
   des secrets et pourrait les remplacer.
4. Vérifier l’accusé de sauvegarde, l’égalité des paramètres lus avant/après et
   l’avancement d’une génération, puis la reprise du flux si celui-ci se reconnecte.
   Ne pas déclencher Undo sur le matériel pour tester la procédure.

La régression `embedded_configuration_undo-neutralize` passe sous ASan/UBSan :
égalité de tous les paramètres sérialisés **avec secrets**, snapshots immuables,
une seule banque de configuration modifiée, journal de maintenance inchangé et
retour arrière ensuite idempotent sur stockage simulé. Ce test supplémentaire
ne remplace ni ne rejoue les 117 validations natives déjà acquises.

**État effectif de clôture : neutralisation non effectuée sur le S3.** La tentative
par l’API s’est arrêtée sur une précondition avant l’enregistrement, sans
confirmation d’une session administrateur utilisable. Aucune nouvelle tentative
d’authentification, réinitialisation d’identité, écriture de configuration ou NVS
brute n’a suivi. L’ancien Undo vers le banc reste donc à considérer comme présent,
selon la dernière histoire authentifiée (219 / 218). La disponibilité ultérieure
de l’endpoint public de ressources ne prouve pas l’accès administrateur.
L’opérateur peut appliquer la procédure ci-dessus avec sa session habituelle ;
la branche ne prétend pas avoir nettoyé cet état matériel.


Contrôles logiciels de clôture : formatage clang-format-21 des 18 fichiers C/C++
touchés, syntaxe Python, `git diff --check`, 149 cibles de liens Markdown locaux,
cohérence du backlog généré et audit des checkpoints : PASS. Revue des 35 fichiers
prévus : aucune donnée privée connue, capture brute ou configuration temporaire
incluse. Les compteurs de progression existants restent inchangés. Le commit local
`c5c6e05aec78688950f95a0904de49b71835053c` contient l’implémentation, les tests et l’outil d’analyse ;
la documentation de clôture est séparée. Aucun nouveau flash, accès C3, essai
matériel ou travail d’optimisation mémoire n’a été effectué pendant cette clôture.
Le push attend l’accord de l’opérateur.
