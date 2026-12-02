# stock_carrier_choice : choix du transporteur à la validation

Odoo 19 (Community et Enterprise, avec ou sans l'application Code-barres). Licence LGPL-3.
Statut : **prototype**, publié par IROKOO à titre de démonstration.

## Le problème

Dans beaucoup d'entrepôts, la commande part avec un mode de livraison « forfait » et
c'est la préparation qui choisit le transporteur réel, au vu du poids et de la destination.
Si l'opérateur valide le bon sans transporteur, Odoo n'appelle aucun transporteur,
**sans aucun message** : pas d'étiquette, pas de numéro de suivi, et le bon validé ne
peut plus être corrigé simplement.

## Ce que fait le module

1. Sur le type d'opération, la case **« Demander le transporteur à la validation »**
   (`ask_carrier_on_validate`) active le contrôle. Elle n'est visible que sur les types
   sortants.
2. À la validation, une fenêtre s'ouvre pour les bons sortants de ce type qui n'ont **ni
   transporteur ni numéro de suivi**. Les autres bons d'un même lot se valident sans
   rien demander.
3. La fenêtre présente une ligne par bon concerné. Le champ « Transporteur pour tous »
   (visible à partir de deux bons) remplit les lignes. Seuls les transporteurs autorisés
   pour le bon sont proposés : société, pays, codes postaux, poids maximal, étiquettes,
   selon le paramétrage standard du transporteur.
4. À la confirmation, le transporteur est écrit sur chaque bon, puis la validation
   standard reprend : appel au transporteur, étiquette, impression. Les autres
   assistants (reliquat, SMS) restent inchangés.

Le même comportement s'applique au terminal code-barres, au formulaire du bon et à la
validation par lots.

## Choix techniques

| Choix | Motif |
|---|---|
| Contrôle côté serveur, dans `_pre_action_done_hook` | L'application Code-barres affiche déjà les assistants que la validation renvoie. Un seul code couvre le terminal, le back-office et les lots, **sans JavaScript** à maintenir. Même mécanique que la confirmation SMS du standard (`stock_sms`). |
| Activation par type d'opération | Ne concerne que l'étape d'expédition voulue (en 2 ou 3 étapes, seule la dernière), sans identifiant en dur. |
| Pas de clé de contexte « skip » | Une fois le transporteur écrit, le bon ne remplit plus la condition : la reprise de la validation passe naturellement. |
| Contrôle des transporteurs autorisés à la confirmation | Le domaine de la liste ne protège que l'écran ; le serveur refuse un transporteur non autorisé. |
| Un bon avec un numéro de suivi mais sans transporteur n'est pas interrogé | Le colis a déjà été pris en charge (saisie manuelle) : demander serait une étape inutile. |

Écarté : rendre le transporteur obligatoire sur le bon, qui bloque l'opérateur au lieu
de lui demander.

## Pièges rencontrés en Odoo 19

- Sans transporteur, `stock_delivery` saute l'appel au transporteur sans message
  (`_send_confirmation_email`). C'est la cause du problème.
- En validation de plusieurs bons, une erreur transporteur survenue après un premier
  envoi réussi devient une simple activité, pas une erreur bloquante.
- Le champ `print_label` du type d'opération doit être coché pour que l'appel au
  transporteur parte à la validation.
- Une expression `invisible` ne peut pas appeler `len()` dans le client web 19.0
  (`EvalError: Name 'len' is not defined`, fenêtre blanche au terminal). Un champ calculé
  booléen la remplace. Le bug a été trouvé par le test du terminal, alors que les tests
  serveur étaient verts.
- `start_tour` s'authentifie en 19.0 avec le login comme mot de passe (8 caractères au
  moins), et il faut le paquet Python `websocket-client` pour jouer un tour.

## Tests

- `tests/test_carrier_choice.py` : 9 cas métier. L'appel transporteur est simulé : aucun
  accès réseau en CI.
- `tests/test_carrier_choice_tour.py` : parcours complet sur le terminal code-barres,
  ignoré si `stock_barcode` n'est pas installé.

```bash
odoo-bin -d <base> -i stock_carrier_choice --test-enable \
  --test-tags /stock_carrier_choice --stop-after-init
```

## Hors périmètre de ce prototype

Choix du transporteur à la mise en colis avec pesée, impression conditionnelle, poids
approché pour les articles sans poids, rattrapage d'un bon déjà validé.
