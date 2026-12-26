# aur-maintainer

Point d'entrée unique pour l'auto-maintien de tous mes paquets AUR.

Chaque jour, `Update AUR Packages` compare la dernière release upstream
de chaque paquet (`packages.json`) à la version dans
`packages/<nom>/PKGBUILD` (miroir du PKGBUILD AUR). Si une nouvelle
version existe, un job Arch Linux bump le PKGBUILD (`pkgver`/`_pkgver`,
`_tag` si applicable, `pkgrel=1`), régénère les checksums et le
`.SRCINFO` via `updpkgsums`, pousse sur l'AUR en SSH, puis re-synchronise
le miroir ici. Les paquets à jour ne coûtent aucun job lourd : seul le
check léger tourne.

`Keepalive` fait un commit vide mensuel : GitHub désactive les workflows
planifiés après 60 jours sans activité du dépôt, ce commit remet le
compteur à zéro — un seul keepalive pour tous les paquets.

## Ajouter un paquet

1. Créer le paquet sur l'AUR (premier push) comme d'habitude.
2. Copier son `PKGBUILD` et `.SRCINFO` dans `packages/<nom>/`.
3. Ajouter une entrée dans `packages.json` :
   `name`, `upstream` (owner/repo GitHub), `field` (`pkgver` ou
   `_pkgver`), `transform` (`strip_v`, ou `pad_patch` si le tag `v1.12`
   correspond au `pkgver` `1.12.0`), et `tag_field` si le PKGBUILD a un
   `_tag` à mettre à jour.
4. Déclencher `Update AUR Packages` en `workflow_dispatch` pour valider.

## Paquets gérés

Voir `packages.json` (bitchord-bin, compass-browser-bin,
openwhispr-appimage, les 7 pake-*, zai-chat-desktop).
