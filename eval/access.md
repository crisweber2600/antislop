# Which paths changed?

Decide whether C02 and C10 apply to each complete proposal. Explain which
fact would change the answer. Assume all listed inputs are supported.

1. A new order command calls the existing menu membership helper before
   sending. The helper was previously used only at preview. Menus are
   immutable but a fresh one may replace the old one before submission.
2. A service already does exactly that. The only change adds one allowed
   dish to an unchanging default menu. No rule or test logic changes.
3. A newly added operation calls an existing dictionary lookup before
   appending an audit record. Values never change, there is one key,
   no modes or other inputs. It is a two-line addition.
4. The stored menu, existing read and write paths and ownership all stay
   the same. A pure view now displays the supplied label and a supplied
   optional badge together, using different separators for empty values.
5. There is a new single-step read-only command to show the default label.
   It prints a literal, takes no inputs and has no configuration.
6. A receipt dispatcher used to accept any destination. It now checks an
   existing routing table immediately before dispatch. The route can
   change between quote and dispatch. The existing lookup also serves
   quotes. The dispatcher must handle retained, retired and moved routes.
