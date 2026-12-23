# CI Lyrical — diagnostic PR #61 et correction

Bilan local au 2026-12-23, établi avant publication : correction implémentée
et validée localement ; validations GitHub hébergées non incluses dans ce bilan.
Périmètre : provisionnement logiciel ROS/Docker, sans matériel, flash ou merge.

## Baseline et reproduction

- `main` distant vérifié : `dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`.
- PR #61 : `df9950bb9e2f943e1b8381d552af0d4d0dc50d35`.
- Worktree d'analyse : `/home/ubuntu/worktrees/ug-ci-lyrical`, branche
  `fix/ci-lyrical-dependency-locks`, créée depuis `origin/main`.
- Le worktree `perf/esp32-resource-lifecycle` est resté propre et inchangé.
- Aucun submodule/gitlink dans cette baseline.
- Les workflows concernés, les deux Dockerfiles concernés et l'adaptateur
  MAVROS n'ont aucun diff entre cette baseline et la tête de la PR.

Les anciennes validations de `main` passaient :
[ROS](https://github.com/Pepeuch/universal-gnss/actions/runs/44769233595),
[Docker](https://github.com/Pepeuch/universal-gnss/actions/runs/44769233776),
[distributions](https://github.com/Pepeuch/universal-gnss/actions/runs/44769233425).
Leur succès historique ne prouve pas une reconstruction avec les dépôts actuels.
Les échecs de la PR sont inspectables dans
[ROS](https://github.com/Pepeuch/universal-gnss/actions/runs/51150267583),
[Docker](https://github.com/Pepeuch/universal-gnss/actions/runs/51150267414) et
[distributions](https://github.com/Pepeuch/universal-gnss/actions/runs/51150267365).

Les reproductions locales utilisent exclusivement le source non modifié de
`main` et la même image que ces jobs :

```text
ros:lyrical-ros-base@sha256:2c189bf7c3778598c7e3146caaad8a5bef6c68a35994656ba1374248e8bab65f
```

| Reproduction sur `main` | Résultat observé |
| --- | --- |
| `docker build --build-arg ROS_DISTRO=lyrical .` | Échec d'édition de liens, symbole `rcl_timer_set_on_schedule_change_callback` absent |
| `docker build --build-arg ROS_DISTRO=lyrical --build-arg WITH_MAVROS=true -f tools/branches/Dockerfile.validation tools/branches` | Échec APT 100 : les quatre versions exactes sont introuvables |
| Même image de validation avec `WITH_MAVROS=false`, puis `python3 tools/branches/validate_ci.py --source-ref dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9 --distribution ros2-lyrical --build-image ug-pr61-main-repro:deps` | Provisionnement réussi, génération/intégrité réussies, build ROS échoué sur le même symbole |

Ces échecs existent donc indépendamment de la PR #61. Le job Docker de
production ne dépend pas de MAVROS : son échec est celui de `rcl`/`rclcpp`.
Les options de distribution `mavros`/`both` échouent plus tôt sur les pins APT ;
`none`/`docker` atteignent l'échec d'édition de liens.

Les commandes hôte ont tourné comme `ubuntu` (UID 1000). Dans les conteneurs,
APT utilise root ; les builds projet et les sondes compilées utilisent UID 1000.

## Cause du symbole manquant

| État | `rcl` | `rclcpp` |
| --- | --- | --- |
| Image de base | `10.4.5-1resolute.20260915.060844` | `32.0.3-1resolute.20260915.061505` |
| Après les installations actuelles | `10.4.5-1resolute.20260915.060844` | `32.0.7-1resolute.20261215.224951` |
| Couple actuel vérifié par sonde de lien | `10.4.6-1resolute.20261215.224103` | `32.0.7-1resolute.20261215.224951` |

Les workflows installent explicitement `rclcpp`, mais pas `rcl`.
Le paquet Debian `rclcpp` courant déclare `ros-lyrical-rcl` sans version minimale :
APT considère donc l'ancien `rcl` installé comme suffisant. `apt-get update`
rafraîchit les index, pas les bibliothèques déjà installées.

Preuve binaire : `nm -D` montre que le nouveau `librclcpp.so` importe ce symbole,
absent des exports de l'ancien `librcl.so`. Une sonde C++ minimale liant
`librclcpp` échoue même sans source Universal GNSS. Dans un conteneur jetable,
la seule mise à jour de `rcl` vers 10.4.6 fournit le symbole ; la même sonde lie
et s'exécute après chargement de l'environnement ROS.

Cela démontre le désalignement des bibliothèques ; cela ne constitue pas une
validation complète du projet avec toutes les dépendances de décembre.

## MAVROS disponible et contrat du projet

Les candidats APT amd64 réellement interrogés au 2026-12-23 sont :

| Paquet | Version courante |
| --- | --- |
| `ros-lyrical-mavros` | `2.18.0-1resolute.20261216.001724` |
| `ros-lyrical-libmavconn` | `2.18.0-1resolute.20261212.182517` |
| `ros-lyrical-mavros-msgs` | `2.18.0-1resolute.20261212.180350` |
| `ros-lyrical-mavlink` | `2026.12.12-1resolute.20261212.180350` |

MAVROS 2.18.0 est distribué pour Lyrical, également visible dans
[l'état officiel des paquets](https://repo.ros2.org/status_page/ros_lyrical_default.html).
Il n'est pas qualifié ici pour l'adaptateur Universal GNSS :
`adapters/mavros/gnss_mavros/CMakeLists.txt` exige
`find_package(mavros 2.16.0 EXACT REQUIRED)`, et le manifest de distribution
et sa documentation déclarent ce contrat. Remplacer seulement les versions
APT par 2.18.0 ne respecte donc pas le contrat actuel.

Le [snapshot ROS du 2026-10-05](http://snapshots.ros.org/lyrical/2026-10-05/ubuntu/)
contient exactement les quatre pins existants :

| Paquet | Version conservée |
| --- | --- |
| `ros-lyrical-mavros` | `2.16.0-1resolute.20260928.093732` |
| `ros-lyrical-libmavconn` | `2.16.0-1resolute.20260928.090729` |
| `ros-lyrical-mavros-msgs` | `2.16.0-1resolute.20260928.090809` |
| `ros-lyrical-mavlink` | `2026.9.9-1resolute.20260909.091024` |

Vérifications effectuées dans un conteneur jetable :

- `apt-get update` valide la signature du snapshot avec la clé dédiée,
  empreinte `4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA`.
- `apt-get install --simulate --no-install-recommends` résout toutes les
  dépendances de l'image de validation avec MAVROS, sans suppression de paquet.
- Les quatre `.deb` ont été téléchargés et leurs SHA-256 correspondent aux
  métadonnées de cet index validé par APT.
- Les candidats `rcl` 10.4.5 et `rclcpp` 32.0.3 correspondent à l'image de base.

L'installation complète du snapshot, le build du plugin, ses tests et le
consommateur installé passent désormais (bilan ci-dessous). La validation
d'exécution est amd64 ; aucune nouvelle qualification arm64 ou matérielle
n'est revendiquée.

## Correction retenue et appliquée après approbation

1. Digest Lyrical ci-dessus et snapshot ROS `2026-10-05` verrouillés
   comme un même ensemble de dépendances, dans le workflow ROS, les deux étapes
   du Dockerfile de production, le Dockerfile de validation et le devcontainer.
   Le bootstrap précède les installations additionnelles ; Kilted est conservé.
2. Source ROS mobile remplacée par le snapshot daté, avec sa clé dédiée et
   vérification d'empreinte et rejet d'autres index ROS effectifs. Aucune
   vérification de signature ou de certificat n'est désactivée.
   Le point HTTP du snapshot fonctionne avec authentification APT ; le point
   HTTPS testé présente un certificat ne correspondant pas au nom d'hôte.
3. Conservation intégrale des quatre pins APT, du `2.16.0 EXACT`, des options
   de distribution, des jobs obligatoires et du consommateur installé. Aucune
   modification C++ de l'adaptateur n'est nécessaire pour cette correction.
4. Bootstrap canonique `docker/ros/lyrical-snapshot.sh`, identique aux blocs
   inline des trois Dockerfiles ; régressions sur cette égalité, la sélection
   des bases et les erreurs clé/index/bootstrap. Les tests de pins sont
   conservés. Le snapshot actif et les versions installées ont été contrôlés
   dans les cinq environnements Lyrical produits. Le bootstrap appartient déjà
   au payload `docker/` du manifest ; l'image de dépendances reste sans COPY/ADD.
5. Tests du générateur/CI, build et tests ROS, images de production et contrat
   runtime, quatre combinaisons et consommateur installé validés localement.
   Syntaxe et espaces contrôlés ; aucun job n'est supprimé ou rendu facultatif.
   La CI hébergée reste à observer après une publication autorisée du correctif.

Installer explicitement le `rcl` actuel réparerait le symbole, mais laisserait
les anciens pins MAVROS introuvables et la résolution transitive mobile.
Passer à MAVROS 2.18.0 demanderait une migration séparée du contrat, avec revue
d'API et validation du plugin. Ces alternatives ne sont pas retenues pour la
correction minimale.

## Reproductibilité et limites

Épingler une version dans un dépôt qui ne la conserve pas provoque un échec
fermé, mais ne permet pas sa reconstruction. Le verrou doit identifier la
source d'artefacts persistante, l'image par digest et les versions attendues.
Une mise à jour doit modifier cet ensemble volontairement et repasser les
validations, sans repli automatique sur une version disponible.

Le snapshot retenu stabilise ROS et les quatre dépendances MAVROS. Les dépôts
Ubuntu restent mobiles : cela ne promet pas un build complet identique octet
pour octet. Pour cette garantie plus forte, il faudra aussi verrouiller une
source Ubuntu datée ou conserver une image de dépendances par digest et les
artefacts nécessaires, avec inventaire des paquets et provenance de release.
Les correctifs de sécurité exigent des mises à jour explicites du verrou.

## Bilan de validation locale

| Vérification | Résultat |
| --- | --- |
| Générateur et politiques CI | 315 tests, PASS ; contrôles ciblés reprovisionnement/snapshot repassés après renforcement de la propagation des erreurs du bootstrap |
| Tests unitaires Docker | 20 tests, PASS |
| Commande de build/tests du workflow ROS, UID 1001 | 166 tests, zéro erreur/échec/skip |
| Distribution Lyrical sans option / Docker | 166 tests chacune, zéro erreur/échec/skip ; génération double et intégrité PASS |
| Distribution Lyrical MAVROS / MAVROS + Docker | 168 tests chacune, zéro erreur/échec/skip ; génération double et intégrité PASS |
| Consommateur installé, nouveau conteneur hors ligne | Exports C++, factory du plugin, démarrage/arrêt des deux nodes PASS ; trois contrats retirés volontairement tous rejetés |
| Image de production Lyrical | Build builder/runtime et assertions du workflow sur labels, UID, outils, interfaces, dépendances dynamiques et codes de rejet PASS |
| Compose | 2 configurations positives et 14 négatives PASS ; aucun démarrage avec un périphérique réel |
| Santé Docker | Transition healthy → unhealthy après arrêt d'un composant, trois échecs requis, PASS |
| Persistance / DNS-NTRIP | Deux recréations, UID/GID et export expurgé PASS ; caster synthétique absent/présent/retiré/rétabli, client inchangé, PASS |
| Kilted | Image de dépendances et image de production construites ; distribution 165 tests PASS ; découverte et résolution des bibliothèques runtime PASS |
| Inventaire Lyrical | Base devcontainer, builder, runtime et deux images de dépendances : rcl 10.4.5 / rclcpp 32.0.3 exacts, seul snapshot ROS daté actif |
| Rejet réel des sources mélangées | Alias supplémentaire du dépôt ROS mobile : bootstrap échoué avant installation |
| Rejet réel d'une mauvaise clé APT | NO_PUBKEY et sortie APT 100, sans exception d'authentification |
| Syntaxe / espaces | Bash, Python, YAML et `git diff --check` PASS ; aucun C/C++ modifié |

Les distributions ont été générées depuis le tree candidat
`51d1276421e3d05b18db7067a79566f873c6d6e3`, référencé par un commit **de fixture**
`fbc7e2f40b4ca097c05ab5961e2dca3107f4e8ff` dans un dépôt jetable local. Cela
permet les contrôles exigeant un SHA immuable sans committer la branche réelle.
Les derniers changements après capture concernent uniquement le renforcement
ciblé des tests de bootstrap et le présent bilan documentaire ; les sources
compilées et le provisionnement sont inchangés. Pendant ces validations, le vrai HEAD et son index sont
restés inchangés. Les labels de l'image locale de test indiquent le HEAD de base ;
les traces du tree candidat décrivent le patch non committé. Ce n'est pas une
image de release publiée.

La commande de build du workflow ROS utilise l'image minimale provisionnée avec
la même liste de dépendances, puis son vrai corps de build/test sous UID 1001.
Les validations de persistance et DNS reprennent les assertions CI avec des
volumes nommés et `docker cp`, car les chemins temporaires du client ne sont pas
ceux du daemon Docker. Le fichier du caster est la fixture existante ; aucun
récepteur ou caster réel n'est utilisé. Compose v5.8.1 a été installé dans le
profil utilisateur pour ces vérifications, avec contrôle du SHA-256 publié ;
aucune dépendance système du dépôt n'a été changée.

La base verrouillée du devcontainer a été construite et inspectée ; sa
reconstruction complète (LLVM et builds externes MAVROS/MAVLink) n'a pas été
exécutée. Son chemin source préexistant est conservé ; la branche MAVLink GBP
reste mobile. Ubuntu et cet outil de développement restent donc des limites
explicites à une reproductibilité intégrale. Le digest de base contient amd64
et arm64, mais aucune nouvelle exécution arm64 ni CI GitHub hébergée n'est
revendiquée.

La procédure de mise à jour du digest, du snapshot, de la clé et des validations
figure dans [le verrou de dépendances ROS](../ros_dependency_lock.md). Les guides
Docker, devcontainer et générateur y renvoient.

Aucun indicateur TODO/roadmap/release n'est clôturé : cette réparation de
provisionnement ne clôture pas de gate de release ni de qualification matérielle.
Aucun changement de surface ROS ou besoin downstream. Les résultats ci-dessus
proviennent de la validation locale avant publication.
Les changements concernent trois Dockerfiles, le workflow ROS, le bootstrap,
les tests de contrat et les guides/rapport. Les preuves locales et le checkpoint
restent sous `.agent/checkpoints/`, disposition `LOCAL_ONLY` ; aucun checkpoint
partagé n'est ajouté, les conclusions réutilisables étant dans ce rapport.

Fichiers du patch :

- Bases : `Dockerfile`, `.devcontainer/Dockerfile`,
  `tools/branches/Dockerfile.validation`.
- Workflow/bootstrap : `.github/workflows/ros2-lyrical.yml`,
  `docker/ros/lyrical-snapshot.sh`.
- Régressions : `tools/branches/tests/test_ros_snapshot.py`,
  `tools/branches/tests/test_lyrical_provisioning.py`,
  `scripts/tests/test_docker_entrypoint_contract.py`.
- Documentation : `docs/ros_dependency_lock.md`, `docs/devcontainer.md`,
  `docs/ros2_docker.md`, `tools/branches/README.md` et ce rapport.
