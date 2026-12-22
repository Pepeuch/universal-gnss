# Resource Lifecycle — qualification SRAM/PSRAM restante

Protocole approuvé le 22 décembre 2026. La phase A a été [interrompue](#exécution-partielle-du-22-décembre-2026). Le scénario
[OOM 64 Kio et sa restauration](ESP32_RESOURCE_LIFECYCLE_OOM_INSTRUMENTATION.md#résultat-physique-du-28-novembre-2026)
sont PASS et ne sont pas à rejouer. Les annulations `header` et `helper` restent
PASS sur leurs scénarios. Ce banc répond à deux questions encore ouvertes sur
l’image normale : l’état mémoire se stabilise-t-il après 50 cycles réseau, et le
service reprend-il un débit réel de 20 trames/s après surcharge ?

## Préconditions et délimitation

- Sur accord du mainteneur, identifier de nouveau le S3, l’application, les détenteurs
  des ports et la configuration. La dernière référence prouvée est l’application
  normale `c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`,
  source `dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`, arène privée de 1 Mio.
  Si la référence diffère, arrêter avant tout patch. Le protocole suppose que le
  firmware normal attendu est déjà installé.
- Capturer l’état logique utilisateur en privé, vérifier HTTPS avec le certificat
  épinglé, puis armer le journal de restauration avant tout changement. Ouvrir la
  maintenance avec les niveaux USB déjà qualifiés et vérifier qu’une lecture de
  statut fonctionne sans changement de boot. Garder un seul propriétaire par port.
- Suspendre temporairement l’entrée UART et ESP-NOW sur le S3 si nécessaire et
  isoler les destinations réelles. Préserver les clés, l’association et les réglages
  GNSS. Le banc utilise Ethernet, une entrée NTRIP synthétique, cinq réceptions de
  publishers locales et un client authentifié du caster S3. Les paquets sont captés
  sur le réseau de test. L’UART et la radio restent surveillés par leurs états et
  compteurs, sans trafic attendu et sans accès au C3. C’est une nouvelle qualification
  mémoire/Ethernet, distincte du précédent test de coexistence avec capture C3.
- Figer avant exécution l’étiquette, la topologie, l’image, les scripts et leurs
  empreintes. Adapter les lanceurs historiques hors matériel à ce périmètre et
  vérifier leurs bornes, leur comptabilité et leur chemin de restauration. Ils
  comportent des préconditions radio et des noms de conteneurs propres à l’époque.
  Réutiliser la fixture `resource_test_caster.py`, ses pauses acquittées, son journal
  des tentatives et le parseur CRC24Q existant. Les sorties doivent disposer d’un
  relevé par trame. Leurs compteurs agrégés seuls ne suffisent pas.

## A. 50 cycles réseau, 100 transitions

1. Établir la référence OFF à froid, puis observer une courte série de relevés OFF
   à cadence fixe pour mesurer le bruit de mesure. Chaque cycle commence et finit
   par une source en pause acquittée. Garder un seul boot pour toute la série.
2. Pour la transition ON, appliquer une révision unique qui active entrée, cinq
   publishers et caster. Vérifier la révision, le lien et la convergence des sept
   endpoints (25 s maximum). Ouvrir un nouveau client caster authentifié. Injecter
   trois trames fraîches identifiables par cycle, lire les sorties pendant l’émission
   et vérifier les séquences et CRC des trois trames aux six sorties. Enregistrer
   séparément les éventuels messages 1005 reçus avant le pulse et identifier leur
   provenance. La preuve nominale est 150 trames par sortie et zéro perte, doublon,
   résidu, CRC invalide ou trame d’un cycle précédent dans un pulse.
3. Pour la transition OFF, confirmer la pause drainée, fermer le client, désactiver
   les sept endpoints dans une seule révision et observer la fermeture des connexions
   du banc et la fin des services (25 s maximum). Vérifier que l’incarnation suivante
   repart sur des connexions neuves. Appuyer cette preuve externe sur les tests
   existants de retrait avec acquittement exact. Le firmware normal n’exporte pas les
   tickets `memory oom` du diagnostic. Ne pas déclarer de mesure matérielle des
   tickets pour les 100 transitions.
4. Échantillonner `/api/resources` et la santé à cadence fixe aux bornes ON/OFF et
   sous charge. Au plus tard lors du contrôle logiciel du lanceur, figer le même
   délai et la même fenêtre d’échantillonnage OFF par cycle. Faire les relevés
   `memory` complets uniquement en quiescence au départ, après le cycle 5 et après
   le cycle 50, lorsque les connexions du banc sont fermées. Comparer les séries
   OFF, notamment les cycles 6–10 et 46–50, et les deux relevés détaillés chauds.
   Consigner le coût et prendre en compte que les relevés API utilisent HTTPS.

Une réserve chaude peut rester allouée si son propriétaire, sa capacité et sa
stabilisation sont établis. Il faut une série stable des octets/blocs alloués,
de la mémoire libre et du plus grand bloc à conditions comparables. Une valeur
finale hors de la variabilité mesurée demande une explication vérifiable dans les
compteurs de propriétaires. Une dérive persistante ou un écart inexpliqué empêche
le PASS. Un résultat positif serait borné aux 50 cycles et à ce profil.

## B. Surcharge et récupération à 20 trames/s

Exécuter une seule séquence, après A et seulement si ses gardes restent satisfaites.
Utiliser les mêmes sept endpoints. Reprendre le profil historique de **100 trames/s
pendant 5 s**, payload RTCM de **1 023 octets**, avec une sortie caster lue normalement
et un second client volontairement lent. Reprendre les trois paliers HTTPS (1, 2 et
3 connexions, dix lectures par client). Figer avant exécution le débit, la taille et
les durées, le moment de fermeture du client lent et la cadence des sondes. Le
profil demande un débit, que le journal doit permettre de comparer au débit réel.

- Borner la surcharge par des identifiants de commande. À l’issue, demander une
  pause avec acquittement de la source et drainage des trames déjà émises. Conserver
  les réceptions, les rejets et la contre-pression par sortie. Garder le timeout
  d’écriture historique d’une seconde. Un timeout rend l’écriture ambiguë, même
  si la trame apparaît côté réception. Un déficit doit être chiffré et attribué
  à une limite connue à l’aide du journal et des compteurs. Une saturation sans
  attribution, un journal incomplet ou des trames fraîches manquantes non expliquées
  font échouer ce volet. Le premier écart de sécurité arrête l’émission.
- Fermer le client lent et en prouver la fermeture. Ouvrir un client caster propre
  pour la reprise, et établir les limites entre anciens buffers et nouveau pulse
  avec les séquences et l’incarnation des connexions. Si un endpoint a reconnecté,
  relever la nouvelle incarnation et refaire la vérification de disponibilité dans
  le délai prévu avant de débuter la reprise. Fenêtre de drainage/reconnexion
  maximum proposée de 25 s. Un arrêt du banc avant la reprise laisse ce volet
  NON QUALIFIÉ et conserve le résultat de surcharge.
- Émettre à **20 trames/s pendant 40 s**. Mesurer le débit réel à la source ainsi
  que p50/p95/p99/max et les trous côté réception. Lire toutes les sorties en
  parallèle et comparer chaque trame aux écritures drainées entre deux pauses
  acquittées. Aucun créneau de production manqué, timeout, CRC invalide, trou,
  doublon ni réordonnancement n’est admis dans cette fenêtre. Conserver le nombre
  réellement émis et reçu par sortie, les compteurs d’erreur et le bilan de la
  période de surcharge dans des résultats séparés.

## Mesures, verdict et retour

- **Statique** : lier le BIN au MAP/ELF archivés correspondants. Présenter les
  sections et réservations permanentes séparément des tâches et allocations
  dynamiques. Une donnée statique sans MAP correspondant reste inconnue.
- **Dynamique et fragmentation** : relever octets et blocs alloués/libres, arène
  TLSF (libre, minimum, plus grand bloc), allocations/refus par propriétaire,
  capacités retenues et marges des piles visibles. Présenter SRAM interne, DMA et
  PSRAM sans les additionner. La mémoire compatible DMA recouvre une partie de la
  SRAM interne. L’arène est une réservation en PSRAM. Comparer les blocs contigus
  entre phases identiques, et relever le minimum depuis le boot séparément. Les
  sondes API ne prouvent aucun minimum continu du plus grand bloc.
- **Gardes existantes** : exiger 96 Kio de SRAM interne libre et 32 Kio de bloc
  contigu sur les échantillons opérationnels. Les limites critiques 48/16 Kio
  restent inchangées. Consigner le minimum SDK initial et l’évolution, signaler
  toute marge défavorable, même historique, et rapporter la cible indicative
  de 150 Kio séparément. Arrêter la série sur perte de preuve d’incarnation,
  violation de garde, erreur nouvelle UART/MAC, refus inattendu, watchdog,
  redémarrage, erreur d’intégrité ou timeout d’un prérequis. Une erreur reste
  enregistrée même si elle survient lors d’un banc mémoire isolé.
- **Restauration** : stopper la source et les clients, vérifier retours OFF et
  fermeture des sockets, restaurer le JSON logique initial, puis vérifier HTTPS
  épinglé et les états d’origine des services, y compris le flux NTRIP et la radio
  si initialement actifs. Vérifier la libération des ports et ne désarmer le journal
  qu’après les preuves de retour. Conserver la première défaillance et toutes les
  étapes partielles. Aucun rejeu automatique.

Les anciens FAIL (100 transitions, rafale avec timeout TCP et 151 trames C3,
128 échecs MAC sur la fenêtre historique de retour) et le débordement FIFO
intermittent de causalité indéterminée restent inchangés. Un PASS mémoire/Ethernet
n’étendrait pas la qualification à la coexistence UART/ESP-NOW ni au RTK terrain.
La revue du protocole et l’autorisation du mainteneur précèdent tout nouveau banc.

## Critères figés avant le banc

Les mesures OFF commencent 2 s après confirmation de la fermeture des connexions
et de la désactivation des sept endpoints. Trois lectures sont lancées à 500 ms
d’intervalle. La médiane donne le point du cycle. Les cycles 6–10 servent de
référence chaude, 46–50 de comparaison. Pour chacun des trois indicateurs
(SRAM libre, plus grand bloc interne, PSRAM libre), la tolérance est l’étendue
max–min des médianes de référence, avec un plancher de 256 octets pour la SRAM
libre, 256 octets pour le bloc et 1 024 octets pour la PSRAM. Les plafonds de
tolérance sont respectivement de 1 024, 1 024 et 4 096 octets. Une référence plus
bruitée donne NON QUALIFIÉ pour la stabilité, sans élargir la tolérance après coup.
Un recul de la médiane 46–50 au-delà de cette tolérance, ou deux fenêtres
consécutives de cinq cycles en dessous de la référence moins cette tolérance,
fait échouer la stabilité, même si les marges absolues restent acceptables.

Les relevés détaillés liés aux cycles 5 et 50 vérifient également les octets et le
nombre d’allocations vivantes par propriétaire, les compteurs d’échec et l’état de
l’arène. Toute rétention supplémentaire inexpliquée empêche le PASS. Le plus grand
bloc de l’arène est comparé avec une tolérance maximale de 4 096 octets. Les
compteurs d’allocations cumulées ne sont pas un indicateur de fuite. La cible de
150 Kio est seulement rapportée. Aucun plancher de sécurité n’est diminué.

Pour le volet Ethernet, le banc envoie exactement trois trames à 1 Hz par cycle,
puis utilise 500 créneaux à 100 Hz et 800 créneaux à 20 Hz pour la phase B, sans
rattrapage des créneaux manqués. Les listes synthétiques autorisent les trois types
produits. Elles ne s’appliquent qu’aux destinations temporaires du banc. Le client
lent ne lit pas le payload pendant le segment à 100 Hz et est fermé dès la pause
source, avant les mesures de reprise. Les journaux du banc restent privés.


## Exécution partielle du 22 décembre 2026

Le banc a tourné sur le Waveshare ESP32-S3 W5500, binaire normal `c679b274…`
vérifié en ROM, avec la fixture sur le réseau de l’hôte et le contrôle sur le
conteneur de travail. Le C3 n’a pas été ouvert. Le journal de restauration a été
armé avant la première configuration temporaire, puis l’état OFF de l’UART et de
la radio a été relu. Les sept tests hors matériel couvraient notamment le passage
de trames CRC24Q sur cinq sorties TCP locales, les décisions mémoire, le refus
d’une écriture Flash et la fermeture du banc distant.

| Critère | Résultat conservé |
| --- | --- |
| Transitions A | **NON QUALIFIÉ**. Onze cycles complets et 23 transitions validées. Le douzième pulse a été livré et les sept endpoints ont été observés désactivés, mais la dernière fenêtre OFF n’a pas été enregistrée en entier. |
| Intégrité RTCM pendant les pulses exécutés | **PASS sur la fenêtre observée**. Les 12 relevés des pulses contiennent 36/36 trames par sortie, soit 216 réceptions exactes sur les cinq publishers et le caster. CRC vérifiés lors de la capture. |
| Marges aux points mesurés | **PASS sur la fenêtre observée**. 111 prélèvements, minimum SRAM libre échantillonné 180 311 B, minimum historique SDK 119 148 B et plus grand bloc échantillonné 77 824 B à chaque relevé. |
| Stabilité chaude sur 50 cycles | **NON QUALIFIÉ**. Les cycles 6–10 sont archivés, mais la série 46–50 et le relevé de tas terminal manquent. |
| Surcharge et récupération à 20 trames/s | **NON TESTÉES**. La phase B était conditionnée à la fin de la phase A. |

À la reprise, le lanceur était absent et les deux conteneurs arrêtés avec le code
137. Le journal était encore armé. Cet arrêt des processus hôtes ne démontre ni
un incident du firmware ni un échec des gardes mémoire. Aucun nouveau cycle n’a
été injecté après l’interruption. La comparaison fixée suppose 50 cycles sur une
seule incarnation et ne peut pas recoller une nouvelle série aux résultats partiels.

La référence chaude (médianes des cycles 6–10) était de 182 419 B libres en SRAM,
77 824 B de bloc contigu et 7 207 724 B de PSRAM libre aux sondes API. L’étendue
sur cette fenêtre était respectivement de 144, 0 et 0 B. Les 150 Kio ont été
atteints sur les échantillons de ce profil isolé. Le minimum historique de boot
est distinct. Une mesure API (ressources et statut sérialisés) prenait environ
1,90 s en médiane, au-delà de l’espacement nominal de lancement de 500 ms. Les
points restent des échantillons, avec leurs heures effectives enregistrées.

| Mesure détaillée | Avant les cycles | Après le cycle 5 |
| --- | ---: | ---: |
| SRAM interne libre / bloc maximal | 185 819 / 77 824 B | 182 967 / 77 824 B |
| SRAM interne allouée / blocs alloués | 157 668 B / 293 | 160 416 B / 319 |
| DMA libre | 178 031 B | 175 179 B |
| PSRAM libre / bloc maximal | 7 277 024 / 7 208 960 B | 7 232 964 / 7 208 960 B |
| Arène libre / minimum / bloc maximal | 1 046 504 / 1 046 504 / 1 032 192 B | 1 034 212 / 1 031 060 / 1 015 808 B |
| Marge de pile console / HTTPS | 2 300 / 18 872 B | 2 300 / 18 632 B |

L’arène réservait 1 048 576 B en PSRAM. Après le cycle 5, les propriétaires
réseau retenaient 65 allocations pour 11 447 B demandés, sans refus SDK ni refus
de propriétaire aux deux points détaillés. Ces valeurs décrivent l’échauffement
et les capacités retenues. Elles ne suffisent pas à établir l’absence de fuite ou de
dégradation progressive. La marge de pile minimale des tâches anonymisées était
de 224 B aux deux points. Aucun MAP associé au BIN normal exact n’a été retrouvé
dans le lot de preuves utilisé, donc aucun bilan statique de cette image n’est
inféré des valeurs du diagnostic OOM.


### Restauration après interruption

**PASS.** Le premier contrôle a refusé la restauration sur un écart de l’état
attendu. La lecture NVS et `ReadEndpoint` ont confirmé que le firmware conservait
les cinq intervalles GGA des publishers lorsque le patch les omettait. Les valeurs
sont restées identiques à la configuration initiale. En ajoutant ces champs
inchangés au modèle du lanceur, l’état relu correspond exactement à la dernière
intention enregistrée. Le contrôle de configuration complète a été maintenu.

Après restauration, la lecture ROM a confirmé le BIN normal `c679b274…`, et la
configuration logique et les blobs privés d’identité étaient identiques à leur
sauvegarde de départ. Le retour HTTPS avec certificat épinglé, le flux NTRIP et le
démarrage radio ont été vérifiés après l’arrêt des deux conteneurs. Journal
`RESTORED`, `restore_required=false`. Aucun flash, aucune opération sur le C3 et
aucun rejeu OOM. Le lanceur a été corrigé hors matériel pour modéliser le patch par
slot. Les sept tests hors matériel passent avec cette correction et le lanceur
exécuté est conservé séparément.

La reprise a confirmé la chronologie côté hôte. Docker a redémarré à 13 h 42 min
15 s UTC, à moins d’une seconde de l’arrêt des deux conteneurs. La comparaison
avec le journal du banc a confirmé que le noyau n’avait pas redémarré à ce moment.
Docker n’a enregistré aucun `OOMKilled` pour ces conteneurs et la conservation des
conteneurs à travers un redémarrage du démon (`live-restore`) était désactivée.
La cause du redémarrage du démon Docker n’a pas été établie.

La suite nécessite une nouvelle série complète sur une seule incarnation. La revue
reste ouverte sur la stabilité chaude des 50 cycles et sur la surcharge suivie de
la récupération à 20 trames/s. Les preuves partielles et les FAIL historiques
restent attachés à leurs campagnes respectives.

## Série autonome après redémarrage du PC

Le banc a tourné dans un conteneur Docker autonome avec le réseau direct de l’hôte,
le seul port USB du S3 et des entrées en lecture seule. La campagne et son journal
ont été conservés dans un volume nommé, sans socket Docker dans le conteneur.
Un test de redémarrage hors matériel a confirmé que le marqueur persistant oriente
le lanceur vers la restauration si le journal est armé, ou vers l’attente sinon.
La phase A a été rejouée une seule fois après la campagne interrompue. Le profil de
charge, le firmware et les gardes mémoire sont ceux du protocole approuvé.

| Qualification | Verdict et preuve |
| --- | --- |
| A — 50 cycles réseau | **PASS.** 100 transitions sur un seul démarrage. Chacune des six sorties a livré exactement les 150 trames prévues, soit 900 réceptions, avec CRC24Q, ordre, séquences et nouvelles connexions vérifiés. |
| A — stabilité mémoire | **PASS sur les 50 cycles.** Médiane SRAM libre 182 439 → 182 443 B (tolérance 256 B), bloc maximal 77 824 → 77 824 B (tolérance 256 B), PSRAM libre 7 207 736 → 7 207 736 B (tolérance 1 024 B). Aucune dérive selon le critère préétabli. |
| B — surcharge à 100 trames/s | **FAIL.** Le `drain()` TCP de la source dépasse son délai de 1 s à la 150ᵉ tentative, environ 1,49 s après le début des tentatives. 149 écritures drainées et une ambiguë. Les 56 trames observées par sortie forment toutes le même préfixe exact. L’arrêt empêche d’attribuer les trames non observées. |
| B — récupération à 20 trames/s | **NON QUALIFIÉE.** Aucun pulse de récupération émis après l’échec de la surcharge. Trois réponses HTTPS observées pendant le scénario B. Les paliers à deux et trois clients n’ont pas été exécutés. |
| Restauration | **PASS.** BIN normal `c679b274…` vérifié, configuration logique et identités d’origine relues à l’identique, services d’origine vérifiés avec HTTPS épinglé, flux NTRIP actif et ESP-NOW démarré. Journal `RESTORED` et désarmé. Le lanceur a enregistré un timeout au nettoyage de B. L’absence de processus du banc a été vérifiée avant l’arrêt du conteneur, puis les services ont été contrôlés de nouveau après son arrêt. |

Pendant la fenêtre observée, le minimum échantillonné de SRAM libre était de
180 027 B (175,8 Kio) et le plus grand bloc est resté à 77 824 B (76 Kio). Le minimum
historique SDK était de 119 020 B. La cible de 150 Kio est atteinte par les
échantillons opérationnels sur ce profil A isolé. Elle n’est pas un seuil de PASS
et ne s’applique pas au minimum historique. Les observations du bloc contigu ne
constituent pas un suivi continu. Les p95 RTCM de A sont de 20,23 ms pour le
premier publisher et 37,60 ms pour le caster, mesurés entre émission par la fixture
et réception par le collecteur.

| Mesure détaillée après OFF | Cycle 5 | Cycle 50 |
| --- | ---: | ---: |
| SRAM interne libre / bloc maximal | 182 967 / 77 824 B | 182 991 / 77 824 B |
| SRAM interne allouée / blocs | 160 416 B / 319 | 160 392 B / 319 |
| DMA libre / minimum historique | 175 179 / 111 232 B | 175 203 / 111 232 B |
| PSRAM libre / bloc maximal | 7 232 964 / 7 208 960 B | 7 232 964 / 7 208 960 B |
| Arène libre / minimum / bloc maximal | 1 033 948 / 1 031 060 / 1 015 808 B | 1 034 224 / 1 031 060 / 1 015 808 B |
| Marge de pile console / HTTPS | 2 508 / 18 712 B | 2 316 / 18 712 B |

Les propriétaires réseau retenaient 69 allocations pour 11 639 B demandés au
cycle 5, puis 65 pour 11 447 B au cycle 50. Aucun refus SDK ni refus des propriétaires
aux deux relevés. La plus petite marge de pile parmi les tâches anonymisées était
de 224 B aux deux bornes. La stabilité mesurée s’applique à A sur 50 cycles et au
profil Ethernet isolé. Le stockage statique du BIN normal reste indéterminé en
l’absence d’un MAP/ELF lié à ce BIN exact.

Le délai d’écriture de B met en évidence une contre-pression observée à la source
TCP. Il ne localise pas à lui seul la cause en aval. Aucun seuil ni délai n’a été
assoupli et B n’a pas été relancé. Les preuves partielles du premier 22 décembre,
les anciens FAIL en coexistence radio et le PASS OOM séparé sont conservés. Le
chantier reste **PARTIAL / HARDWARE_REQUIRED** pour la surcharge et la récupération,
avec un PASS acquis pour les transitions et la stabilité mémoire en Ethernet isolé.
Aucun flash, commit ou push.

La suite est définie dans le [scénario de récupération TCP indépendant](ESP32_RESOURCE_LIFECYCLE_TCP_RECOVERY.md).
La phase A est acquise et sera réutilisée sans rejeu. Le résultat de la surcharge
ci-dessus reste FAIL, même si ce nouveau scénario démontre la reprise.

### Clôture de la campagne Ethernet

La phase A est acquise. Le timeout à 100 trames/s reste un FAIL de surcharge.
Le [banc TCP corrigé](ESP32_RESOURCE_LIFECYCLE_TCP_RECOVERY.md#résultat-unique-avec-le-banc-corrigé)
a ensuite validé le retrait et la récupération indépendante à 20 trames/s.
Ces résultats constituent la clôture du périmètre mémoire Ethernet. La
rétention sur surcharges répétées et la coexistence UART/radio restent ouvertes.
