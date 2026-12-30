# Validation réelle du filtre ESP-NOW — 30 décembre 2026

**PASS dans le périmètre A–E : S3 relais NTRIP → C3 USB.** Ce verdict ne clôt
ni l’acceptation ESP-08, ni les qualifications historiques Resource Lifecycle,
ni les autres contextes physiques du filtre.

## Baseline et protection

- S3 Waveshare S3 ETH / W5500, Flash 16 Mio, PSRAM 8 Mio, puce révision 0.2.
  Application HTTPS issue de l’arbre validé
  `3e50b2720587d1ef5857dcfa066a85ed875bdfb4`, base `1548a94` avec sources modifiées.
  SDK 6.1, chaîne `esp-15.2.0_20251204` ; binaire de 1 600 512 octets, SHA-256
  `429df628cecfe18ecda159e7a6c7505231ba0ee9c371aa631d4192fa3d335be6`.
- C3 SuperMini, firmware USB existant conservé. Aucune écriture, aucun flash ni
  commande de configuration envoyée au C3. Son image n’a pas été relue pour en
  produire une nouvelle empreinte ; la compatibilité observée porte sur ce C3.
- Base GNSS opérateur sur le toit, flux NTRIP déjà utilisé. Aucun réglage du
  récepteur n’a été modifié. Modèle et firmware du récepteur non vérifiés dans ce
  banc de transport ; aucun récepteur rover n’était connecté pour mesurer un FIX RTK.
- Même hôte Linux `7.0.0-56-generic`, x86_64, utilisateur normal. Identités USB et
  propriétaire des ports contrôlés ; fichiers sensibles conservés hors Git.

La sauvegarde antérieure ne correspondait plus exactement à la Flash courante.
La mise à jour de trois secteurs NVS du préfixe, suivie d’une vérification ROM
indépendante de l’intégralité des 16 Mio, a produit une sauvegarde actuelle valide.
La configuration applicative sélectionnée était toujours en génération 208.
Aucune cause particulière n’est attribuée aux différences NVS.

La table de partitions correspond à celle du SDK validé. Seule l’application
active à `0x20000` a été remplacée. Une vérification intégrale après écriture a
confirmé les octets attendus, y compris toutes les zones protégées : NVS/TLS,
bootloader, table, métadonnées OTA et autres partitions. Une image de retour
arrière de la partition applicative d’origine était disponible. Le certificat
HTTPS d’origine a été vérifié avec validation de chaîne et de nom, sans repli HTTP.

## Méthode de capture

Le [banc A–E](ESPNOW_RTCM_FILTER_BENCH.md) utilise un proxy NTRIP temporaire
authentifié : une connexion amont par connexion S3, journal des trames valides
écrites/drainées vers le S3, puis capture USB C3 simultanée. Aucun octet RTCM n’est
réécrit. Les deux journaux utilisent l’horloge monotone du même hôte ; les époques
GNSS de constellations différentes ne sont jamais comparées entre elles.

Les deux secondes initiales et finales de chaque capture USB sont exclues de la
comparaison stable. Pour A, la référence intérieure utilise une marge de trois
secondes à chaque bord, comparée à cette fenêtre USB plus large. Les données de
bord sont conservées. Les captures A et D ont chacune deux ruptures MSM hors de
la fenêtre stable ; des octets initiaux non alignés ont également été écartés
avant la première trame valide. Leur origine précise n’est pas démontrée.
Il n’y a aucune rupture MSM dans les fenêtres stables.

La vérification hors ligne des fichiers bruts confirme les CRC24Q, tailles et
empreintes des journaux : **12 fichiers, 2 591 trames vérifiées**, dont
**1 008 trames USB C3**. Les intervalles de capture ne couvrent pas toute la durée
des connexions du proxy ; soustraire les totaux globaux ne mesurerait pas une perte.
Après marges, 857 trames USB sont comparées et 170 chaînes MSM complètes sont
rapprochées de leurs occurrences d’entrée. Les occurrences identiques ne sont pas
transformées en nouvelles observations ni dédupliquées pour masquer des différences.

## Résultats

| Essai | Durée de capture | Trames C3 capturées | Chaînes MSM stables complètes et identiques à l’entrée | Suppressions volontaires pendant la fenêtre mesurée |
| --- | ---: | ---: | ---: | --- |
| A — désactivé | 45 s | 250 | 41 | 0 |
| B — minimum commun 1 s | 45 s | 180 | 25 | 72 trames MSM |
| C — minimum commun 2 s | 60 s | 179 | 22 | 152 trames MSM |
| D — règles non-MSM indépendantes | 45 s | 200 | 41 | 4 par type, 41 par intervalle ; 0 MSM |
| E — D après redémarrage | 45 s | 199 | 41 | 5 par type, 40 par intervalle ; 0 MSM |

- A : les **202 trames de référence de la fenêtre intérieure** sont retrouvées
  identiques dans la fenêtre USB comparable. Ce résultat borné ne prétend pas
  qualifier toutes les transitions de connexion ni une liaison radio sans perte.
- B/C : les groupes observés sont `1077 + 1087 + 1097 + 1127`. Aucun groupe stable
  reçu partiellement ni aucune trame stable sans équivalent identique en entrée.
  Les quatre trames de resynchronisation initiale de chaque activation positive
  sont comptabilisées séparément comme incomplètes, avant la fenêtre mesurée.
- D : `1006(10),1230`, MSM conservés sans décimation. Dans la fenêtre stable,
  quatre 1006 et quatre 1230 sont reçus, aucun 1033. Les écarts USB entre 1006
  conservés sont 10,046 / 10,030 / 10,910 s. Les autres types non-MSM n’étaient
  pas présents dans ce flux observé et ne sont donc pas qualifiés par ce cas.
- E : la lecture ROM des banques NVS, CRC vérifiés, confirme la politique exacte
  en génération 218 et les configurations des cinq publishers inchangées.
  Le redémarrage est attesté par de nouveaux octets de journal de boot, puis par
  la reprise du flux. **Aucune politique n’est réappliquée après ce reboot avant
  la capture E.** Quatre 1006, quatre 1230 et aucun 1033 dans la fenêtre stable ;
  écarts des 1006 : 10,875 / 10,050 / 10,930 s.

Une cadence est un **minimum entre admissions**, pas une fréquence GNSS exacte.
Sur ce flux, les écarts d’époques GPS conservées en B sont de 1 ou 2 s ; en C,
de 2 ou 3 s. C’est la conséquence de l’arrivée des chaînes autour des échéances,
sans retiming ni réécriture des observations. Régler 1 s ne promet donc pas 1 Hz.

Dans les cinq fenêtres : **zéro nouvelle erreur TX, trame invalide radio, perte
de file ou admission refusée** dans les compteurs S3, et aucun abandon de chaîne
par incohérence, expiration ou dépassement du tampon pendant la mesure. L’ACK MAC
n’est pas présenté comme preuve de réception GNSS. Un groupe entièrement absent
en B/C ne reçoit pas une attribution individuelle arbitraire : les compteurs de
filtre et de transport restent distincts et les décisions ne sont pas journalisées
par époque dans le firmware.

## Gardes mémoire et fin du banc

Le minimum **échantillonné** des cinq fenêtres est de **147 371 octets internes
libres (143,9 Kio)**, avec **43 008 octets (42 Kio)** pour le plus grand bloc.
Les gardes usuelles 96/32 Kio passent aux prélèvements. Le minimum historique de
boot, inférieur à 96 Kio, reste enregistré séparément et n’est pas transformé en
PASS d’un minimum continu. Les diagnostics locaux relevés n’indiquent pas de
nouvelle allocation échouée. Aucune injection OOM, surcharge ou nouvelle campagne
de qualification SRAM/PSRAM n’a été conduite.

L’objet du filtre occupe **9 752 octets en PSRAM**. Désactiver le filtre conserve
ce bloc jusqu’au reboot, conformément au contrat. Les fenêtres n’ont pas exercé
les limites physiques huit trames / 300 ms ; leurs régressions restent logicielles.

Des prévols ont été interrompus avant toute capture utile : console non acquittée
avant un retour USB natif correct, puis marqueur d’arrêt résiduel du proxy. Le
mode de reset et les auxiliaires ont été corrigés, les paramètres opérateur
restaurés. Ce ne sont pas des passes ajoutées à A–E ni des échecs effacés d’une
campagne radio. Le reset USB natif avec attente de boot a été vérifié sur cette
baseline ; aucune cause fondamentale plus générale n’est affirmée.

À la clôture : nouvelle application S3 conservée, paramètres NTRIP opérateur
rétablis et flux observé, radio active, filtre désactivé demandé et appliqué,
tampon vide, certificat HTTPS conservé. Dernier prélèvement : 148 155 octets libres
internes, plus grand bloc 43 008, pression normale ; zéro erreur TX/invalid depuis
le boot E. Ports série libérés et deux conteneurs temporaires supprimés.

Le rétablissement porte sur les paramètres **actifs**. Le précédent réglage du
mécanisme de retour arrière est encore celui du banc, génération 218 : un Undo
immédiat rétablirait le proxy désormais arrêté. La sauvegarde initiale est conservée
pour une restauration historique exacte ; aucune réécriture brute de NVS n’a été faite.

Restent distincts et non qualifiés ici : source GNSS locale/UART, récepteur rover
et FIX RTK, autres matériels, charge réseau mixte, endurance, surcharge et anciens
échecs Resource Lifecycle. Aucune publication, aucun commit ni push n’avait été fait à la clôture du banc.

## Suivi de clôture de la branche

Les mesures A–E ci-dessus restent celles du banc, sans nouvelle campagne ni
nouveau flash. Le [contrat et la procédure Undo](ESPNOW_RTCM_FILTER.md#clôture-et-ancien-réglage-undo-du-banc)
décrivent une sauvegarde vide conservant les valeurs actives, vérifiée par un
nouveau test logiciel ciblé. La tentative API de finalisation s’est arrêtée avant
l’enregistrement ; la neutralisation n’est pas revendiquée sur le S3. L’avertissement
sur l’ancien Undo reste applicable. Aucun accès au C3 ni nouveau contrôle série
n’a été effectué pendant cette finalisation.
