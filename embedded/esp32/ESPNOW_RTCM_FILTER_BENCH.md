# Banc réel A–E : S3 relais NTRIP et capture USB C3

Préparation autorisée le 24 décembre 2026, reprise puis exécutée le 30 décembre.
Le [rapport A–E](ESPNOW_RTCM_FILTER_FIELD_20261230.md) donne les résultats bornés.
Ce protocole qualifie le nouveau
[filtre radio](ESPNOW_RTCM_FILTER.md) ; il ne reprend pas la campagne historique
SRAM/PSRAM. Aucun changement de la base GNSS du toit n’est requis.

## Topologie et référence

```mermaid
flowchart LR
  Base[Base GNSS du toit / NTRIP] --> Tee[Proxy NTRIP temporaire authentifié]
  Tee --> Ref[Capture des trames écrites vers le S3 + journal monotone]
  Tee --> S3[S3 Gateway utilisé comme relais NTRIP]
  S3 --> Radio[Filtre radio puis fragmentation existante de 220 octets]
  Radio --> C3[C3 actuel]
  C3 --> USB[Capture USB passive + journal monotone]
```

Une seule connexion amont est ouverte par connexion S3. Une seconde souscription
indépendante à la base ne sert pas de référence exhaustive. Le proxy conserve le
flux amont et, séparément, les trames valides écrites et drainées vers le S3. Il
ne génère, ne modifie et ne convertit aucune trame ; un CRC invalide arrête le banc.
Le journal distingue remise au TCP local et traitement réel par le S3 :
`drain()` ne prouve pas à lui seul la réception par l’application distante.

Les journaux entrée et USB partagent le même hôte Linux et sa même horloge
monotone. Les horloges GNSS brutes restent propres à chaque constellation et ne
sont pas converties en temps hôte. Les reboots/reconnexions commencent de nouvelles
fenêtres ; les compteurs de démarrages distincts ne sont jamais soustraits.

## Préparation et protection

- Identifier les deux cartes par leur chemin USB stable, jamais par un ancien
  numéro `ttyACM`. Vérifier le propriétaire du port avant chaque accès.
- Enregistrer firmware S3, identité TLS vérifiée, paramètres de routage,
  configuration persistante, association radio et mesures mémoire actuelles.
- Faire une sauvegarde ROM complète et vérifiée des 16 Mio du S3 avant toute
  écriture. Conserver Flash/NVS, clés, certificats, mots de passe et captures
  contenant la position du toit hors Git, avec accès privé.
- Préparer la restauration de l’application et de la configuration originales.
  Vérifier la partition active et l’absence de chevauchement avec NVS/TLS,
  bootloader, table et autres partitions. Une mise à jour éventuelle reste limitée
  à l’application S3 ; aucune réinitialisation d’identité ni nouvel appairage.
- Employer le binaire S3 HTTPS déjà validé, dont l’empreinte doit correspondre au
  rapport SDK. Ne pas remplacer le TLS par HTTP pour faciliter le banc.
- Vérifier passivement que le C3 délivre des RTCM CRC-valides sur USB. Conserver son
  firmware actuel si cette compatibilité est confirmée ; ne pas le reflasher.

Le S3 observé au prévol utilise `dfb158e7`, SDK 6.1, HTTPS fonctionnel, radio
active sans quarantaine. Il ne contient pas encore le nouveau filtre. Les erreurs
radio cumulées observées sont historiques et ne sont pas remises à zéro pour les
masquer : seules les variations dans chaque fenêtre seront attribuées à l’essai.

## Séquence courte proposée

Avant la séquence, vérifier les types réellement fournis par la base. Les essais
B/C supposent les MSM7 de cette base ; le filtre autorise les MSM observés sans
conversion et ne permet pas de retirer individuellement une variante liée.

| Essai | Politique radio | Capture prévue | Vérification |
| --- | --- | ---: | --- |
| A | `filter_enabled=false` | 45 s | Référence transparente ; aucune suppression par la politique ; comparer les octets et les pertes de transport |
| B | Activé, `msm_enabled=true`, `msm_interval_s=1`, autres types sans restriction | 45 s | Groupes liés complets à l’admission ; une seule cadence pour les quatre constellations MSM7 |
| C | Même sélection, cadence commune 2 s | 60 s | Décimation des chaînes entières, sans réécriture ; compteurs volontaires distincts des erreurs |
| D | MSM autorisés sans décimation, règles non-MSM indépendantes | 45 s | Un type périodique ralenti et un type volontairement absent de la liste ; autres types conservés |
| E | Conserver D, redémarrer le S3 et vérifier la configuration persistée | 45 s après reprise | Nouvelle fenêtre de démarrage, mêmes règles persistantes, reprise NTRIP et capture USB |

Pour D, construire la liste à partir des types observés en A, avec au plus 32
règles. Par exemple, ralentir 1006 à 10 s et omettre 1033 uniquement s’ils sont
présents ; conserver les autres types non-MSM observés. Ne pas inventer une
suppression « démontrée » pour un type absent du flux. Les édits du filtre ne
doivent pas modifier les règles des publishers NTRIP.

Une cadence est un **intervalle minimal**, pas une promesse de fréquence exacte :
une arrivée un peu avant l’échéance peut faire sauter une époque supplémentaire.
À cadence positive, la première fin de chaîne sert à la resynchronisation.
Les huit trames / 300 ms et la fraîcheur d’origine restent applicables.

## Mesures et verdicts

Relever avant/après chaque fenêtre : configuration demandée/appliquée, occupation
et pic du tampon, compteurs de filtrage, abandons, admission refusée, trames TX,
ACK MAC, erreurs TX, pertes de file, erreurs CRC/réassemblage et mesures mémoire.
Conserver les transitions entre fenêtres et exclure de la comparaison stricte les
bords d’activation/reconnexion, explicitement identifiés. Ne pas effacer ces données.

| Couche | Attribution permise |
| --- | --- |
| `filtered_type`, `filtered_interval`, `filtered_msm` | Suppression volontaire au filtre |
| `incomplete`, `incoherent`, `overflow`, `invalidated` | Abandon local de chaîne ou resynchronisation, pas perte RF prouvée |
| `admission_failed`, pertes de file / péremption | Refus ou perte locale après politique |
| `tx_failures`, CRC/réassemblage, différences entrée/USB | Échec de transport observé ; l’ACK MAC seul ne prouve pas la réception GNSS |

En A, toute trame absente de la sortie n’est pas due au nouveau filtre désactivé.
En B/C, un groupe totalement absent peut être volontairement filtré ou perdu
entièrement : les compteurs permettent un bilan global, mais ne donnent pas un
journal de décision par époque. Ne pas attribuer arbitrairement chaque absence à
la politique. Vérifier les chaînes observables et publier les ambiguïtés restantes.

Les captures vérifient CRC24Q, type, station, IODS, époques par constellation,
liens MMI, ordre interne et identité des octets. Une référence d’entrée elle-même
incomplète n’est pas rendue complète par le filtre. Un abandon local volontaire
de la chaîne entière et une réception radio partielle doivent rester distincts.

Les gardes usuelles sont **96 Kio libres internes / 32 Kio de plus grand bloc**
aux prélèvements, sans nouveau seuil. Les minima historiques sont enregistrés
séparément ; ils ne décrivent pas la pression mémoire actuelle. Contrôler les
ressources compactes environ toutes les cinq secondes. Suspendre la séquence en
cas de passage sous ces gardes, allocation échouée nouvelle, watchdog, quarantaine,
redémarrage inattendu ou corruption de capture. Garder les échecs et restaurer
l’état opérateur ; ne pas lancer de boucle d’optimisation ni répéter jusqu’à PASS.

Le banc est borné à 600 s pour le proxy, huit connexions S3 au plus,
8 Mio de données transmises et 30 000 trames ; chaque capture USB dure au plus
120 s, 4 Mio ou 10 000 trames. Les fichiers sont privés et les auxiliaires sont
locaux, sans nouvelle file dans le firmware. Après les essais, arrêter le proxy,
libérer les ports et rétablir les paramètres NTRIP/radio opérateur. Si un retour
d’application est nécessaire, utiliser uniquement l’image et le plan de restauration
vérifiés, jamais une ancienne recette appliquée sans contrôle.

Ce montage ne comprend pas de récepteur GNSS rover connecté à la sortie du C3 :
il ne qualifie donc ni un FIX RTK ni l’endurance radio globale. Les verdicts
fonctionnels et les limitations de transport restent séparés.
