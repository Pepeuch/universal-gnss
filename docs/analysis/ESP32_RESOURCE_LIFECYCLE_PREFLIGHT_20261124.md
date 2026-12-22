# Resource Lifecycle — préflight du24 novembre2026

Ce rapport conserve les observations historiques du 24 novembre. L’essai OOM isolé
[a été qualifié le 28 novembre](ESP32_RESOURCE_LIFECYCLE_OOM_INSTRUMENTATION.md#résultat-physique-du-28-novembre-2026).
Le [protocole SRAM/PSRAM restant](ESP32_RESOURCE_LIFECYCLE_MEMORY_PROTOCOL.md)
actualise les prochaines étapes.

État : **PARTIAL / HARDWARE_REQUIRED**. Préflight en lecture seule, sans flash,
configuration écrite, changement radio, reconfiguration UM982 ou nouvelle campagne.
Les [résultats du21 novembre](ESP32_RESOURCE_LIFECYCLE_QUALIFICATION_20261121.md)
sont conservés. L'[anomalie FIFO](ESP32_RESOURCE_LIFECYCLE_RESUME_20261121.md)
reste close pour cet exercice : intermittente, causalité non démontrée.

## Dépôt et processus

Branche `perf/esp32-resource-lifecycle`, HEAD
`dc0de642aa69424501f1f2e30e20dfb169e11a96`, index vide, aucun sous-module.
Toutes les modifications locales préexistantes sont préservées, dont l'instrumentation
`ug_memory_diagnostics.cpp`, qui n'est pas présumée installée sur la carte.
Les sources commitées ESP32, core et protocoles sont identiques au snapshot logiciel
validé `e31e2d96daf7e3c152826fbd5cb4807087a1c5b7` : aucune répétition des suites
logicielles n'est nécessaire pour un simple changement de session.

Aucun flash, collecteur ou banc précédent actif. Les anciens conteneurs matériels
sont arrêtés. Deux nouveaux conteneurs SDK isolés, sans réseau ni montage des sources,
ont seulement été préparés avec les mappings USB actuels ; aucun outil ROM exécuté.
Identifiants USB stables des deux cartes visibles ; S3 sur `ttyACM1`, C3 sur `ttyACM0`.
Ces numéros ne constituent pas une identité de carte. Lors de cette phase passive initiale, les efuses n’étaient pas encore relus ;
la vérification ROM autorisée ci-dessous résout ce point.

## Observations actuelles, sans injection

HTTPS du S3 vérifié avec le certificat conservé. Métadonnées : source
`dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`, `modified=false`, ESP-IDF6.1.
NTRIP connecté et flux actif. Radio démarrée canal1, hors quarantaine. UART désactivé,
cinq publishers désactivés. Ces métadonnées ne prouvent pas à elles seules le SHA256
exact de l'application : le binaire64Kio historique avait aussi la même source.

Prélèvement initial :148931octets internes libres, bloc maximal43008octets,
PSRAM globale libre7220852octets, minimum historique interne83516octets.
Les gardes instantanées96/32Kio sont satisfaites sur ce prélèvement ; le minimum
historique reste inférieur à96Kio et n'est pas présenté comme un PASS de ce critère.
La cible indicative150Kio n'est pas atteinte (déficit4669octets), sans assimilation
à une nouvelle mesure de pleine charge. Ne pas additionner SRAM et DMA, ni libre
PSRAM global et libre de l'arène : les régions/réservations se recouvrent.

Les états de services publiés sont `running`/erreur0, sauf fonctions volontairement
désactivées. Marges de pile publiées : routeur4232, entrée NTRIP9960, caster9960,
propriétaire GNSS7228, contrôle radio1996, supervision réseau9960octets.
Il s'agit de télémétrie des workers, pas d'un recensement complet FreeRTOS.
Aucune commande mémoire globale n'a été utilisée sur les cartes pendant ce préflight.

Capture passive C3 pendant environ21s, avec purge initiale comptabilisée pour ne
pas présenter les octets déjà tamponnés comme de nouvelles observations :
**103 nouvelles trames RTCM CRC-valides**,34659octets, aucune erreur de parsing,
aucun octet incomplet à la fermeture. Aucun ordre UGCFG, reset explicite ou
changement DTR/RTS envoyé. Le port est fermé après observation.

Fenêtre S3 encadrante : +115 trames transmises,+251 ACK,+0 échec MAC,+0 invalide,
+0 abandon, hors quarantaine. Ces fenêtres hôte distinctes ne permettent pas de
comparer directement115 et103 comme une mesure de perte. La source NTRIP réelle
ne fournit pas ici de séquence de référence. Les84 erreurs MAC du premier relevé
étaient historiques et ne sont pas confondues avec ces nouveaux événements.
La réception actuelle confirme l'exécution d'un chemin RTCM/radio sur le C3,
mais pas l'identité binaire ni l'égalité de sa NVS avec la sauvegarde.

### Changement de démarrage à clarifier

L'uptime S3 passe de1364s (lecture10:51:58UTC) à90s avant la capture
(vers10:53:51UTC), puis progresse à112s pendant cette dernière. Aucun accès série
S3, ordre de redémarrage ou écriture n'a été effectué par l'agent avant ce constat.
La capture est stable dans son propre démarrage ; le préflight entier ne l'est pas.
Une question est posée au mainteneur sur un éventuel redémarrage manuel vers10:52UTC.
Cause **indéterminée** tant que cette information ou une preuve ne la résout pas ;
aucune attribution automatique à la mémoire, au watchdog ou à l'UART.

## Matrice d'acceptation réconciliée

| Critère | Verdict | Preuve et limite |
| --- | --- | --- |
| TLSF PSRAM, absence de fallback SRAM, allocations/libérations inter-tâches | **PASS logiciel** | Preuves SDK/QEMU et suites enregistrées sur les sources exactes ; pas une nouvelle campagne physique. |
| Non-régression native | **PASS logiciel réutilisé** |112 tests ASan/UBSan, dix démarrages SDK/QEMU et reproduction sur leur baseline conservée. |
| Réception C3 actuelle | **PASS observation bornée** |103 trames CRC-valides passives, aucun nouvel échec MAC dans la fenêtre ; pas de mesure de perte bout en bout. |
| Gardes96/32Kio | **PASS aux prélèvements** |148931/43008octets actuellement ; historique nominal126667/34816octets. Pas un minimum continu démontré. |
| Cible indicative150Kio | **FAIL cible / non atteinte** |Déficit actuel4669octets ; déficit historique en charge26933octets. Ce n'est pas un abaissement de la garde96/32. |
| Annulation header | **PASS scénario existant** |Fermeture341,530ms, retrait et absence de nouvelle erreur vérifiés. |
| Annulation helper | **PASS scénario existant** |ClientHello, fermeture227,291ms avant le timeout5s ; pas une preuve de handshake TLS complet. |
|100 transitions | **FAIL campagne précédente** |Dernière tentative : trois échecs MAC, zéro transition validée. Échecs historiques conservés. |
| Absence de fuite/fragmentation au terme des50 cycles | **NON TESTÉ au terme** |Campagnes interrompues ; rétention contractuelle et piles conservées ne sont pas automatiquement des fuites. |
| Rafale | **FAIL campagne précédente** |Timeout TCP malgré151 trames C3 ; pas de nouvelle tentative. |
| Récupération complète20trames/s | **NON TESTÉ au terme** |Interrompue après échec producteur. |
| OOM64Kio sur la source finale | **NON TESTÉ / non qualifié** |Image installée puis retirée ; pas d'injection finale démontrée. L'ancien succès ea269/41trames ne qualifie pas cette source. |
| Identité binaire exacte S3 `c679…`, C3 et NVS courantes | **PASS lecture ROM autorisée24nov** |Applications exactes, partitions et configurations comparées ; voir résultats ci-dessous. |
| Stabilité de démarrage pendant tout le préflight | **NON DÉMONTRÉ** |Uptime diminué avant capture ; intervention manuelle à clarifier. |

## Prérequis avant une nouvelle campagne

1. Terminer la comparaison exacte des binaires/NVS et la remise en fonctionnement
   normal après lecture ROM. Cette lecture implique un bref redémarrage : confirmation
   demandée pour respecter la phase sans modification, aucune écriture Flash/NVS proposée.
2. Ne clôturer la récupération C3 qu'après ces comparaisons et la preuve de réception.
3. Conserver les échecs100/rafale. Une nouvelle qualification, si justifiée par les
   préconditions rétablies, exige une étiquette unique et un protocole préalable ;
   elle ne remplace pas les résultats anciens et n'est pas lancée par ce rapport.
4. Revoir le banc OOM avant toute exécution : client caster neuf après changement
   de source, EOF et délais bornés, observation du propriétaire à zéro avant toute
   désactivation artificielle, bornes de trace, distinction refus arène/SDK, quiescence
   avant vérification d'intégrité, trames fraîches après reconnexion et restauration
   indépendante de l'image normale. Toute écriture firmware nécessite une nouvelle
   autorisation explicite, avec sauvegarde et vérification complètes.

Aucun flash, modification GNSS, radio, clé ou firmware, commit, push ou merge.
Les données brutes et identités/configurations privées sont hors Git. Les seuils
et buffers n'ont pas été modifiés. Qualification globale toujours PARTIAL.

Contrôle après fermeture du port C3 : uptime S3 à475s, radio hors quarantaine,
+1873 transmissions et+4045 ACK depuis la fin de la capture, sans nouvel échec MAC.
Ces ACK supplémentaires ne sont pas présentés comme des trames USB observées.
Aucun propriétaire série dans les deux conteneurs SDK préparés. À la fin de cette phase passive, les deux questions (lecture ROM avec redémarrage
bref, intervention manuelle vers10:52UTC) n’avaient pas encore reçu de réponse.
L’autorisation explicite reçue ensuite a permis uniquement les lectures ROM et
la remise en fonctionnement décrites ci-dessous.


## Lecture ROM autorisée et retour aux applications existantes

Lecture sans stub, une carte à la fois, avec contrôle avant chaque accès de
l'identifiant USB stable, du mapping effectif et de l'absence de propriétaire série.
Aucune commande d'écriture Flash/NVS, de configuration ou d'appairage envoyée.

- **S3** : application exacte
  `c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`,1592720octets,
  offset0x20000 ; contenu identique à la sauvegarde complète conservée.
- **C3** : application exacte
  `d8a354d155c5056e4eeb86b95bac7d707bd2d6ea85d0643dc1ea6c804f14a743`,704240octets,
  offset0x10000 ; contenu identique à la sauvegarde complète conservée.
- Bootloaders, tables de partitions et zones post-NVS du préfixe identiques sur
  les deux cartes. JSON S3 persistant complet identique à l'original ; blobs
  d'authentification et d'identité TLS inchangés ; tous les blobs rover C3 identiques.
- Enregistrement d'association CRC-valide, MAC croisées, clé et canal1 concordants.
  Aucune clé, identité privée ou sauvegarde n'est incluse dans les documents Git.

Applications existantes remises en marche par les redémarrages autorisés. Le C3
reprend automatiquement son application sans commande UGCFG ni modification de
configuration ; nouvelle observation passive après remise en marche S3 :
**103 trames CRC-valides**, aucune erreur du parseur ni octet incomplet final.
Cette fenêtre est distincte des103 trames de la première observation.
HTTPS vérifié contre le certificat conservé, NTRIP connecté et flux actif,
Ethernet/HTTPS/NTRIP/caster `running`, radio démarrée canal1 hors quarantaine.
Après fermeture des ports :148923octets internes libres, bloc43008, PSRAM libre7220852,
minimum historique83516octets. Aucun outil de flash ou collecteur série restant.

**Le retour radio sans nouvel échec n'est toutefois pas validé.** Entre le relevé
S3 au début de la remise en fonctionnement (uptime7s) et le contrôle terminal
(uptime195s), les compteurs augmentent de128 échecs de transmission et128 invalides.
Les journaux disponibles comportent quatre callbacks MAC négatifs explicites
(ticks84772,84862,84952,98812ms). Ils ne permettent pas de classifier exhaustivement
les128 échecs ni d'en attribuer la cause à la fermeture USB, aux interférences,
au S3 ou au C3. Aucun compteur historique n'est soustrait pour cacher ces erreurs.
Les103 trames reçues ne prouvent pas une livraison sans perte sur toute la fenêtre.

Le checkpoint de récupération C3 est **clos dans son périmètre initial** : identité
des applications/partitions, intégrité des associations persistantes et retour à
l'application normale avec réception RTCM observée. Son contrat distinguait cette
récupération de la qualification de livraison radio. La vérification terminale
sans nouveau défaut reste **FAIL** dans le Resource Lifecycle actif ; elle n'est
ni supprimée, ni transformée en PASS par la clôture du checkpoint de récupération.
Pas de réassociation, répétition sélective ou diagnostic radio indépendant.

### Causes de reset déjà disponibles

La lecture de la console existante avant ROM a conservé133octets, sans ligne de
cause de reset exploitable. Le contexte noyau n'est pas accessible à l'utilisateur
courant ; aucun privilège n'a été ajouté pour le contourner. Les logs des redémarrages
de maintenance autorisés sont archivés séparément : ils ne prouvent pas la cause
du redémarrage historique vers10:52UTC. Celle-ci reste **indéterminée**, sans
attribution mémoire/watchdog et sans nouvelle instrumentation.

## Plan minimal proposé — aucune exécution autorisée par ce plan

1. **Sécuriser seulement le banc OOM existant et le revoir hors matériel.**
   Traiter EOF/délais, nouveau client caster après changement de source,
   comptabilité des trames et de l'incarnation, fenêtre de preuve propriétaire
   réellement libéré avant toute désactivation, puis intégrité en quiescence.
   Si ces préconditions ne peuvent être démontrées avec l'image existante,
   annoncer NO-GO plutôt qu'ajouter silencieusement une instrumentation firmware.
2. **Une qualification OOM isolée, après nouvelle autorisation explicite.**
   Réutiliser l'image non publiable64Kio déjà construite et vérifiée, source finale
   identique. Sauvegarde/contrôle complets, application seule, source synthétique,
   refus réel/catch, retrait/libération, intégrités et nouvelles trames après retry.
   Toute configuration temporaire doit être explicitement incluse dans l'accord.
   Restauration indépendante obligatoire de l'application normale exacte et de
   toute la configuration/TLS/association, même si le test échoue. Ce scénario
   mémoire peut être isolé de la radio et ne la qualifierait pas.
3. **Une seule campagne de stabilité mémoire sur l'image normale, si autorisée
   et si les préconditions sont satisfaites.** Étiquette nouvelle,50cycles/100
   transitions, charge définie, comptabilité des sorties et capture C3. Les erreurs
   radio actuelles empêchent encore de considérer ce prérequis comme acquis.
   API pendant les phases actives ; relevés détaillés aux bornes quiescentes.
   Comparer états chauds équivalents, capacités conservées et pente mémoire :
   propriétaires/piles/historiques retenus conformément au contrat ne sont pas
   automatiquement des fuites. Gardes96/32 et48/16 inchangées ; arrêt au premier
   nouvel écart MAC/UART/OOM/watchdog. Aucun rejeu jusqu'à PASS.
4. **Traiter la rafale seulement après revue de l'échec déjà conservé.**
   Clarifier le bilan écrit/tamponné/drainé et la backpressure à partir des logs,
   sans relever arbitrairement le timeout1s. Un protocole de surcharge/récupération
   éventuellement corrigé doit être approuvé avant un unique essai ; il ne changera
   pas rétroactivement le FAIL précédent. Header/helper et les preuves logicielles
   encore valides ne sont pas à rejouer.

À la fin, séparer preuves de libération, absence de fuite sur la durée réellement
observée, marges échantillonnées, cible indicative150Kio non atteinte et anomalies
radio résiduelles. Aucun nouveau banc, OOM, flash, commit ou push effectué ici.
