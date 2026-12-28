# Slave Camp quest property declarations

Scope: migrate scalar legacy Critter quest declarations in `Scripts/NP/SlaveCamp` to the requested Common uint8, OwnerSync, Persistent and Mutable form. Preserve the owner's edited `scBernardo.fos` and the dictionary-shaped `LambadaQuestStats` pending a type decision.

Steps: inspect declarations and consumers; convert scalar declarations; review the diff and run applicable checks. Acceptance requires matching declarations and no unrelated edits. Existing quest documentation describes the target flags; no general guide change is needed.

Legacy saved data and quest-state semantics require separate migration and gameplay verification; changing a declaration alone does not convert -1 into 0.

Result: scalar declarations converted; `scBernardo.fos` preserved, dictionary left unchanged. `git diff --check` passed. Compilation could not start because `Build/Auto` is absent; configuration was not approved. Bake and runtime validation remain outstanding.
