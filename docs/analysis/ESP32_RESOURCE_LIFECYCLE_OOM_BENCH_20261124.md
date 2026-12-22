# Resource Lifecycle — sécurisation hors matériel du banc OOM64Kio

> Repère historique : ce rapport concerne l'image `cde106…`, dont le NO-GO est conservé.
> La [revue finale du 28 novembre](ESP32_RESOURCE_LIFECYCLE_OOM_INSTRUMENTATION.md)
> décrit l'instrumentation de l'image `91365772…` et le protocole actualisé, sans essai matériel.

24 novembre2026, branche `perf/esp32-resource-lifecycle`, HEAD
`dc0de642aa69424501f1f2e30e20dfb169e11a96`. **NO-GO pour une qualification
matérielle complète avec l'image OOM existante.** Aucun accès aux cartes, flash,
ordre NVS, banc réseau réel ou nouvelle compilation pendant cette intervention.
Les vérifications ROM/C3 sont clôturées et n'ont pas été répétées.

Ce document complète le [préflight](ESP32_RESOURCE_LIFECYCLE_PREFLIGHT_20261124.md)
et le [protocole historique](ESP32_RESOURCE_LIFECYCLE_QUALIFICATION_20261121.md).
Les100 transitions FAIL, la rafale FAIL et les erreurs de transmission récentes
restent ouverts ; ils ne sont ni rejoués ni reclassés par ces tests logiciels.

## Image examinée et blocage de preuve

Le BIN privé existant est identifié hors matériel par SHA256 complet :
`cde106bb06fd940a251527a3a2ba252bdf5bcd22d07c42e541865bc96ff20e0c`,
1593952octets, préfixe ELF `6ac837888dc84a3d`. Provenance : source
`dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`, arbre
`50f5e582127b355421cf27658e50580d4ec1b06b`, variante `fault64k`,
`-DUG_NETWORK_ARENA_BYTES=65536 -DUG_NETWORK_ALLOCATION_TEST=1`, non publiable.
La vérification de ces fichiers ne prouve aucune exécution physique.

| Critère | Ce que l'image expose | Conclusion |
| --- | --- | --- |
| Refus d'allocation privé réel | Compteur des refus owner1, distinct du hook d'échec SDK | Mesurable ; exiger un delta depuis la même incarnation. |
| Entrée dans le catch approprié | `owner_catch=0 kind=bad_alloc` | Mesurable, mais ce marqueur est imprimé **avant** `EndpointFailure`. |
| Nettoyage owner1 à zéro avant disable/retry | Compteurs par la seule commande `memory`, retry après1seconde | Pas d'observation atomique post-nettoyage ; une lecture opportuniste peut manquer la fenêtre. |
| Intégrité après quiescence | `memory` enchaîne recensement et deux parcours d'intégrité | Pas d'ACK firmware de quiescence des propriétaires/helper ; pause source insuffisante. |
| Reprise après changement de source | Nouvelle connexion amont et nouvelle socket caster, trames CRC/séquencées | Mesurable ; conserver l'ancienne socket contredit la politique caster. |

Références exécutables :
[EndpointFailure et GuardedCooperativeTurn](../../embedded/esp32/components/ug_services/src/ug_network_cooperative.hpp),
[contrat d'intégrité de l'arène](../../embedded/esp32/components/ug_network/include/ug_network_allocation.hpp),
[diagnostics mémoire](../../embedded/esp32/components/ug_platform/src/ug_memory_diagnostics.cpp).
L'analyse vise aussi la version commitée des diagnostics, celle de l'image,
sans confondre l'instrumentation FIFO locale préexistante avec le firmware installé.
Astra a confirmé ces limites par une revue indépendante en lecture seule.

L'absence d'une observation de zéro n'infirme pas le nettoyage implémenté.
Elle empêche de le qualifier. Un zéro obtenu **après** désactivation des endpoints
ne démontre pas la libération provoquée par OOM. Un simple `sleep`, une hausse de
l'arène, une répétition jusqu'à zéro ou le retrait d'une exigence ne résolvent pas
ce blocage. Une preuve indépendante validée des compteurs post-nettoyage/pré-retry
et de la quiescence serait nécessaire. Aucune interface existante suffisante n'a
été identifiée ; aucune instrumentation firmware n'a été ajoutée dans ce travail.

## Corrections du banc, sans adapter matériel actif

[resource_oom_bench.py](../../embedded/esp32/native/tools/resource_oom_bench.py)
fournit des primitives testées hors matériel :

- EOF terminal pendant l'en-tête, budget4096octets et délais **absolus** bornés,
  même si le pair délivre lentement des octets ; préservation du premier payload.
- Fermeture de l'ancienne socket caster et nouvelle connexion après une nouvelle
  incarnation amont ; un EOF de l'ancienne connexion n'est pas une panne de reprise.
  Ne jamais ouvrir un caster avant la phase de remplissage pour le laisser sans lecture.
- Journal de traces borné à une nouvelle fenêtre, refus des traces remplacées ou
  tronquées, détection de terminate/reset/watchdog également **après** le catch.
- Identification de l'ELF et intersection des origines de boot encadrées par les
  observations hôte. Ne pas comparer directement uptime ESP et horloge hôte.
- Comparaison exacte des séquences, tailles, timestamps d'émission et incarnations,
  sans doublon, perte ou trame incomplète. Refus également des identités de trame
  présentes sur plusieurs connexions amont chevauchantes : une séquence identique
  ne prouve pas à elle seule la provenance de la nouvelle connexion. Les octets doivent d'abord passer le
  parseur CRC24Q strict existant ; corruption et octets parasites restent fatals.
- Vérification indépendante de chaque exigence de refus/catch/libération/retrait/
  intégrité. Un échec SDK inattendu n'est pas assimilé à l'injection privée.
- Journal de restauration armé durablement **avant toute mutation**, fichiers0600
  en répertoire privé, sauvegarde atomique/fsync, erreurs de nettoyage séparées de
  l'erreur principale, reprise après interruption et maintien de l'obligation si
  une étape échoue. Les réglages utilisateur ne peuvent être réactivés avant la
  vérification de l'image normale.

L'ancien lanceur local `lifecycle-oom-probe.py` est remplacé par un gate hors
matériel : il retourne toujours `NO-GO`/code2 et ne peut lancer aucune opération
série, réseau ou flash. Son texte original est conservé localement, non versionné.
Les primitives sont testables avec des transports et actions simulés ; **aucun
contrôleur physique complet n'est qualifié par ces simulations**.

[resource_test_caster.py](../../embedded/esp32/native/tools/resource_test_caster.py)
conserve ses compteurs historiques. L'option explicite `--oom-ledger` ajoute un
journal borné16384tentatives, une identité d'exécution explicite, l'identifiant de
boot de l'hôte et une incarnation par connexion. Le dépassement échoue sans
suppression d'anciennes entrées. Le journal détaillé reste désactivé par défaut
pour ne pas limiter les autres campagnes. Le contrôle OOM porte `run_id` et
`request_id`, sans réutilisation d’une requête pour une commande différente ;
son historique est borné128requêtes. Le snapshot accuse réception seulement après la fin des write/drain
et constate zéro écriture en vol. **Cela ne prouve que la pause de la source hôte,
pas la quiescence firmware.** Les snapshots sont remplacés atomiquement ; un nom
de résultat OOM déjà présent est refusé avant l'ouverture des listeners.

Une écriture dont `drain()` échoue peut déjà avoir livré des octets. Elle reste
`ambiguous`, même si le compteur historique `source_frames` n'a pas augmenté.
Pour la reprise, comparer le journal de la nouvelle connexion aux trames reçues,
pas deux snapshots espacés du compteur agrégé. L'identité de boot hôte doit être
commune à la source et au collecteur avant toute mesure de latence. Un compte de
trames seul ne prouve ni l'ordre, ni l'absence de doublon, ni la provenance.

## Procédure requise avant toute future écriture — non autorisée aujourd'hui

**Barrière préalable : NO-GO tant que les deux preuves firmware manquantes ne
sont pas accessibles.** Ne pas installer `cde106` pour tenter une mesure qui
nécessite déjà une interface absente. Une modification d'instrumentation éventuelle
nécessite une décision explicite ; elle n'est pas faite ici.

Une fois ce blocage levé et une autorisation matérielle reçue, le contrôleur devra
respecter exactement cet ordre, avec une étiquette unique et sans écraser de preuve :

1. Identifier de nouveau le S3 par USB stable/efuse, jamais par numéro tty seul ;
   vérifier l'exclusivité du port et l'arrêt des bancs/collecteurs. Le C3 ne doit
   recevoir aucune écriture. Ne pas présumer que les mappings du24novembre sont
   encore valides. Les anciens scripts visant `ug-p0-hardware`/ACM0 ne sont pas
   directement réutilisables : la résolution actuelle doit remplacer ces constantes.
2. Sauvegarder **l'état courant complet** dans un répertoire privé, vérifier le
   digest et les données relues, les partitions/OTA sélectionnées, l'application
   attendue, le JSON persistant et les blobs auth/TLS/association. Les anciennes
   sauvegardes ne remplacent pas cette sauvegarde préalable actuelle.
3. Vérifier BIN/ELF/MAP/provenance exacts des images de test et de retour. Préparer
   le plan application seule avec `prepare_update.plan`, depuis la sauvegarde
   effectivement vérifiée. Refuser tout changement bootloader/table/NVS/OTA.
4. Armer le journal `restore_required=true`, avec digests des références et ordre
   de restauration, **avant** la première écriture de configuration. Préparer un
   chemin de restauration indépendant du résultat du banc et testé hors matériel.
5. Désactiver temporairement radio et UART sans modifier clés, association, canal
   ou récepteur. Isoler les seuls endpoints synthétiques, vérifier les retraits
   exacts et le helper inactif avant les intégrités initiales. Les seuils96/32 et
   48/16Kio restent inchangés ; enregistrer les minima sans les transformer en PASS.
6. Installer seulement l'application approuvée après les gardes de sauvegarde et
   de compatibilité, puis vérifier ses octets et le préfixe protégé avant reboot.
   Identifier sa nouvelle incarnation. Aucun effacement global.
7. Démarrer le scénario avec source contrôlée en pause accusée, journal neuf,
   échéances globales :8s fixture,15s connexion,45s injection,12s reconnexion,
  4s en-tête caster,5s collecte après pause. Tout dépassement est FAIL, sans relance
   sélective. Aucun `memory` en phase active ; capturer le refus, le catch, puis
   **la preuve indépendante** de nettoyage avant disable/retry. Un échantillon
   manqué reste NON QUALIFIÉ. Surveiller les fautes jusqu'à la fin, pas jusqu'au catch.
8. Après changement de source, fermer le caster ancien, constater une nouvelle
   connexion amont dans le même boot S3, ouvrir un nouveau caster, puis seulement
   reprendre un pulse borné. Pauser avec ACK, terminer la capture bornée, comparer
   l'intégralité de la plage au journal. Aucune preuve radio/C3 n'est revendiquée
   dans ce scénario mémoire isolé.
9. Retirer les endpoints de test et constater les ACK de retrait/helper quiescent
   avant les intégrités finales. Une configuration acceptée ou un service marqué
   `disabled` ne remplace pas à lui seul cet acquittement de cycle de vie.

## Restauration indépendante, sur succès, échec ou interruption

Le journal suit cet ordre : arrêter la source, fermer les clients, arrêter la
fixture, retirer les endpoints, restaurer/vérifier l'application normale,
restaurer les paramètres logiques originaux, puis vérifier le retour normal.
Les actions reçoivent un délai absolu borné ; elles doivent respecter ce délai et
réappliquer les gardes d'identité/exclusivité avant chaque accès. Une erreur
n'efface jamais l'erreur principale ni l'obligation de restauration.

Référence de retour archivée : application normale
`c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`,
1592720octets. La compatibilité **hors matériel** du couple existant a été vérifiée
avec `prepare_update.plan` sur une représentation reconstruite du backup : écriture
application à `0x20000`, bootloader/table compatibles, sans opération réelle.
Cette représentation reconstruite n'est **jamais** un fichier de restauration à
écrire. La cible/offset doivent être recalculés depuis le backup frais avant toute
intervention. Le plan indique explicitement `power_loss_atomic=false`.

Après retour normal vérifié, restaurer le JSON utilisateur original par le mécanisme
existant, sans écraser la NVS brute. Comparer les paramètres persistants et blobs
TLS/auth/association aux références privées ; le journal NVS n'est pas tenu d'être
identique octet pour octet. Vérifier HTTPS avec le certificat conservé, NTRIP,
radio selon les activations originales, profils/paramètres GNSS inchangés, puis
fermer les outils et vérifier les ports libres. Ne lever `restore_required` qu'après
**toutes** ces vérifications. En cas d'image normale non vérifiée, ne pas réactiver
les paramètres réseau/radio utilisateur sur l'image OOM.

Un `finally` ne s'exécute pas après SIGKILL, perte du poste ou coupure d'alimentation.
Il n'existe donc pas de garantie physique automatique fournie par ce code. Le journal
durable reste armé ; à la reprise, aucune injection n'est autorisée : vérifier les
identités/ports et l'image réellement installée, puis reprendre la restauration
autorisée. Si la sauvegarde, l'image, les préconditions ou la carte ne sont plus
identifiables, arrêt et intervention opérateur, sans effacement/rekey ni restauration
aveugle. Les tests simulés du journal ne qualifient pas ce contrôleur physique absent.

## Validation exécutée et verdict

Commandes sans matériel :

```sh
python3 -m unittest discover -s embedded/esp32/native/tests -p test_resource_oom_bench.py -v
python3 -m unittest discover -s embedded/esp32/native/tests -p test_capture_tools.py -v
python3 .agent/checkpoints/lifecycle-oom-probe.py
```

28 nouveaux tests hors matériel et9 tests existants des outils de capture : PASS.
Le test historique de non-écrasement affiche volontairement une ligne `FAIL` du
programme testé ; le test lui-même et la suite sont réussis. Les transports réseau,
listeners et actions de restauration sont simulés ; les tests de capture existants
emploient uniquement des PTY logiciels. Aucun S3/C3 n'est ouvert.
Vérification des artefacts existants et plan de compatibilité de retour : PASS
hors matériel, avec verdict d'acceptation conservé **NO-GO**. Le lanceur doit sortir
avec code2/NO-GO, ce qui est son comportement attendu, pas un PASS matériel.
Syntaxe et `git diff --check` sont vérifiés séparément avant remise.

Aucun firmware modifié ou recompilé, aucune qualification physique nouvelle, aucun
commit/push/merge. Pas de nouvelle investigation UART/radio. **Le travail logiciel
prépare et sécurise le banc ; il ne clôture pas l'acceptation OOM64Kio ni le chantier
Resource Lifecycle.** Prochaine décision : rendre les preuves manquantes observables
avec autorisation spécifique ou apporter une observation indépendante validée sur
l'image exacte ; sinon maintenir le NO-GO sans écriture sur le S3.
