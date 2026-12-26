# A partner's welcome, and how the character is claimed later

**Now:** a private link `/twin/#welcome=<id>.<key>` opens one sealed file, `twin/data/welcome/<id>.bin` (AES-GCM: model, poses, name, greeting). The words alone lie sealed beside it in `<id>-card.bin`, so that the gift stands at once while the land loads. The key sits after the `#`, which browsers do not send to a server. The page takes it out of the address bar and keeps it in that browser. Anyone who has the full link can open it, so it is sent to one person only. "Claim my character" only says that claiming opens later. Nothing is stored about him anywhere but in his own browser.

`node scripts/welcome/pack.mjs <private folder>` seals a new model under the same link. Delete `LINK.txt` first for a new link.

## Claiming, once accounts are ready (not built)

1. He signs in to the Playground himself. No account is made for him.
2. The map hands the Playground a one-time claim code, stored in the sealed file next to the name, never in the address of a page. The Playground knows only a SHA-256 of that code.
3. One transaction checks that the invitation is open and unexpired, and that this account has not used one; then it marks the invitation used and creates the character for that account. A second use fails and says only that the invitation has been used.
4. The model moves to private storage that only his account can read. The model is an appearance. It gives no roles, funds, items, share or right in the land.
5. The account becomes the source; the copy in the browser is then a cache and is cleared when he signs out.

**Declining or deleting:** "This is not for me" is offered beside the claim and in his account later. It closes the invitation and deletes the stored model. We then also remove the `.bin` from the site. The sealed file stays in the public git history, unreadable without the key; if the link itself has leaked, history must be rewritten too. Private source pictures and models are deleted on request.

**Before it is switched on:** his written yes to the likeness, the owner's yes to the database change below, and a test with two accounts and one code.

## Proposed database change (text only, not run)

```sql
create table public.character_invitations (
  id uuid primary key default gen_random_uuid(),
  code_sha256 bytea not null unique,
  model_path text not null,                 -- private bucket
  status text not null default 'open' check (status in ('open','claimed','declined','expired')),
  expires_at timestamptz not null,
  claimed_by uuid unique references auth.users(id) on delete set null,
  claimed_at timestamptz
);
alter table public.character_invitations enable row level security;   -- no policies: only the claim function reaches it
-- claim_character(code text): security definer, fixed search_path, for signed-in users only.
--   update ... set status='claimed', claimed_by=auth.uid(), claimed_at=now()
--   where code_sha256=sha256(convert_to(code,'UTF8')) and status='open' and expires_at>now() returning ...;
--   no row: one neutral error. Otherwise create the character row in the same transaction.
```

## Sources

The body, face base and skeleton are from Microsoft Rocketbox (MIT, © 2020 Microsoft), reshaped and repainted by hand-written scripts. The gate is our own code, drawn after the real one. No photograph is part of any file here.
