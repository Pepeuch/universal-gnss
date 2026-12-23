# Resource Lifecycle — protocole de reprise du21 novembre2026

État initial : PARTIAL / HARDWARE_REQUIRED. Aucun verdict global à ce stade.
Ce protocole est consigné **avant** les nouveaux bancs. L'[investigation FIFO](ESP32_RESOURCE_LIFECYCLE_RESUME_20261121.md)
est close avec la conclusion officielle : débordement intermittent observé,
causalité non démontrée. Ses résultats A1/B/A2 sont conservés sans nouveau rejeu.

## Préconditions et invariants

Branche `perf/esp32-resource-lifecycle`, HEAD `dc0de642aa69424501f1f2e30e20dfb169e11a96`.
Firmware normal : application originale main-dfb, SHA256
`c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`.
Ne pas installer les comparateurs FIFO ; modification locale de diagnostic conservée.
Identifier les cartes/ports, maintenir un seul propriétaire série et vérifier
HTTPS avec le certificat courant établi par USB. Configuration utilisateur initiale
relais/UM982 restaurée en fin d'exécution, sans changement de clés, partitions ou TLS.

Un état ROM DOWNLOAD a été observé à la réouverture de la maintenance pendant le
préflight ; aucune campagne n'avait commencé. Le journal de reset USB est conservé.
Redémarrage contrôlé de l'application existante, sans flash ni écriture de configuration,
puis nouvelle vérification des services avant toute qualification.

## Modification explicite du protocole des100 transitions

Les commandes `memory` complètes par cycle sont retirées du **banc local uniquement**.
Le firmware, le recensement par défaut et les gardes ne sont pas modifiés.
Cette campagne ne doit pas être présentée comme équivalente à celle comportant
un recensement global après chacun des50 cycles.

- Relevé `memory` complet avant activation temporaire de l'UART, réseau de test
  désactivé et source arrêtée. Relevé terminal dans les mêmes conditions, après
  dernier contrôle UART puis désactivation de son entrée.
- Pendant chaque cycle : `/api/status` et `/api/resources` pour mémoire disponible,
  plus grand bloc, uptime, états/erreurs/retrait des sept endpoints, compteurs UART
  et ESP-NOW. Les seuils96/32Kio restent obligatoires ;48/16 ne sont pas abaissés.
- Garder les50 cycles ON/OFF, trois trames synthétiques par cycle, cinq publishers,
  caster authentifié,150 trames fraîches C3 vérifiées par CRC et séquence.
- UART UM982 temporairement activé avec ses réglages existants, sans commande au
  récepteur ni changement de profil. Exiger sa progression et aucune augmentation
  des compteurs d'erreur, y compris les gardes historiques du banc.
- Contrôler continuité du démarrage par uptime/hôte monotoniques, identité ELF aux
  deux extrémités, compteur d'allocations SDK, refus C++ par propriétaire et échecs
  JSON. Les résultats des100 transitions restent provisoires jusqu'à ces contrôles
  terminaux et à la restauration réelle de la configuration utilisateur.
- HWM/piles et fragmentation détaillée sont des mesures d'extrémité ; les marges
  API sont des prélèvements, pas une preuve de minimum continu entre prélèvements.

Chaque échec reste un échec, avec journaux et capture conservés ; arrêt de la série,
pas de répétition sélective jusqu'à obtenir un PASS. Les anciens échecs restent ouverts.

## Autres qualifications préparées

`header` : annuler une connexion ayant envoyé sa requête NTRIP et attendant son
en-tête. `helper` : annuler après observation du ClientHello TLS, avant le timeout
normal de connexion. Vérifier fermeture réelle du socket et retrait des endpoints,
absence de reboot/nouvelle erreur et maintien des marges. Pas de recensement global
pendant l'opération ; relevés complets seulement aux frontières quiescentes.

Rafale préparée :100trames/s pendant5s, payload1023octets, puis20trames/s pendant40s,
cinq publishers, caster avec clients rapides/lent,1/2/3clients HTTPS et capture C3.
Distinguer surcharge et récupération : tout déficit est comptabilisé et documenté,
aucune perte MAC/UART/OOM/watchdog n'est ignorée. Un résultat de récupération sans
perte ne signifie pas que la rafale entière était sans perte. Exiger des séquences
strictes après drainage et publier séparément le bilan de la rafale initiale.

OOM : image diagnostique64Kio de la même source finale, application seule après
sauvegarde/vérifications ; aucun binaire d'injection ne devient firmware normal.
Prouver refus réel, capture au bon gestionnaire, retrait des destinations/libération
du propriétaire, intégrité des tas, absence de reboot/terminate puis nouvelles trames
après reconnexion. Le vieux script d'observation seul ne donne pas un verdict :
l'absence de capture ou un échantillon de libération manqué restent non qualifiés.
Restauration indépendante de l'application originale et de la configuration, même
si un critère échoue. Les allocations refusées **injectées** appartiennent uniquement
à ce scénario, et ne constituent pas un PASS d'absence d'OOM sur firmware normal.

## Traçabilité et livraison

Étiquettes uniques, résultats bruts privés et scripts locaux hachés ; aucune clé,
sauvegarde NVS/Flash ou trace de position versionnée. Aucun commit/push/publication.
Les résultats seront renseignés ci-dessous, sans transformer les procédures en preuves.

## Déviation bornée pour les annulations — avant exécution

La tentative100 actuelle a échoué dès la première activation : trois échecs MAC,
zéro livraison C3, zéro transition validée ; UART sans erreur. Résultat conservé,
sans répétition automatique. Les annulations TCP/TLS restent évaluables séparément,
car elles ne produisent aucun RTCM. Une quarantaine radio préexistante sera
enregistrée comme dégradation globale et devra rester strictement inchangée pendant
header/helper ; aucune nouvelle trame routée, émission, ACK, erreur ou abandon admis.
Toutes les gardes TCP/TLS, uptime, mémoire, allocations et UART sont maintenues.
Un succès local ne qualifiera ni la radio ni sa restauration fonctionnelle.

## Capture USB de la rafale — adaptation préalable

Pour la rafale, la capture locale conserve un unique propriétaire série avec DTR
explicitement maintenu depuis le redémarrage contrôlé du C3 et OPEN/RUN jusqu’à
la fin de la fenêtre. Aucun flash, écriture de configuration ni changement radio.
Cette adaptation évite de dépendre des valeurs implicites des lignes de contrôle
USB à la fermeture/réouverture ; leur rôle dans les précédents échecs MAC demeure
non démontré. La tentative100 échouée reste conservée et ne sera pas rejouée.
Les gardes de séquences, CRC, erreurs MAC/UART et marges de la rafale restent intactes.

La préparation rafale01 a été interrompue avant émission : le helper historique
retournait dès une trame CRC-valide déjà tamponnée, avant la confirmation OPEN/RUN
requise par la nouvelle capture. Source restée à0 ; aucune rafale physique exécutée.
Correction locale du préflight : ignorer ces octets et exiger la réponse au nonce
de ce démarrage. Capture/script initial et résultat sont conservés ; la prochaine
étiquette désignera le premier essai de rafale réellement armé, sans effacer ce refus.

## Résultats conservés après interruption et récupération

| Qualification | Résultat démontré |
| --- | --- |
|100 transitions | **FAIL** : première activation, trois échecs MAC, zéro livraison C3 et zéro transition validée. UART sans nouvelle erreur. Aucun rejeu sélectif. |
| Annulation header | **PASS local** : socket fermé341,530ms après demande, endpoints retirés, garde mémoire/UART/allocations conservée. |
| Annulation helper | **PASS local** : ClientHello observé, fermeture227,291ms après demande, avant le timeout normal5s ; retrait et gardes vérifiés. |
| Rafale01 | Préflight interrompu avant émission ; résultat et script initial conservés. |
| Rafale02 réelle | **FAIL** : timeout TCP du producteur,151 trames CRC-valides capturées sur C3. Le nombre de trames entièrement comptabilisées par le producteur était150 ; une écriture en attente peut déjà avoir livré des octets avant son timeout. Aucun bilan sans perte n'est déduit de ces deux compteurs. |
| Récupération à20trames/s | **Non qualifiée** : phase interrompue après le timeout du producteur. |
| OOM64Kio | Image installée et démarrée, mais aucune exécution d'injection ni réussite retrouvée dans les journaux ; **non qualifié**. |

### Récupération matérielle du21 novembre2026 — sans nouvel essai

À la reprise, les anciens conteneurs matériels et bancs étaient arrêtés, sans outil
de flash actif. Le S3 était le seul périphérique USB visible. Son identité efuse
et sa Flash ont été contrôlées ; lecture ROM complète de l'application confirmant
l'image OOM `cde106bb06fd940a251527a3a2ba252bdf5bcd22d07c42e541865bc96ff20e0c`.
La configuration persistante correspondait au profil temporaire inactif prévu.
Une lecture via stub a échoué sans fichier complet ; la lecture ROM seule déjà
validée a ensuite réussi. Les journaux des deux opérations sont conservés.

L'application normale originale
`c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`
a été restaurée **seule**, après contrôle du préfixe et du digest de la Flash entière.
Application vérifiée et préfixe protégé identique avant démarrage. La configuration
utilisateur a ensuite été restaurée par la maintenance ; une nouvelle lecture NVS
confirme le JSON initial complet sélectionné par génération/CRC, avec blobs
`ug_auth` et `ug_identity` identiques aux sauvegardes. Le journal NVS lui-même
n'est pas identique octet par octet, conformément au contrat de restauration logique.
Aucun effacement global, changement de partitions ou compilation de firmware.

Après redémarrage : source `dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`,
`modified=false`, HTTPS vérifié contre le certificat établi par USB, Ethernet,
HTTPS, entrée NTRIP et caster `running`, NTRIP connecté avec flux actif.
Configuration relais/UM982 d'origine, UART désactivé, cinq publishers désactivés,
radio activée canal1 ; MAC, clés et réglages GNSS conservés.

**La livraison radio n'est pas validée** : dernier relevé407 échecs MAC, zéro ACK,
service démarré hors quarantaine. Le C3 n'est pas détecté en USB pendant cette
récupération : son firmware et sa configuration actuels ne sont pas vérifiés.
L'absence USB ne démontre pas à elle seule la cause des échecs RF. Aucun flash ni
nouvelle association du C3 effectué.

Le collecteur S3 est arrêté, son port visible est libre et HTTPS/NTRIP ont été
revérifiés **après fermeture du port série**. Aucun banc OOM, source synthétique,
qualification ou outil de flash n'est actif. Les anciennes preuves sont conservées.
La configuration et le binaire S3 sont restaurés ; la récupération complète des
deux cartes reste bloquée sur l'accès USB au C3. Aucun PASS global, commit, push,
merge ou publication.
