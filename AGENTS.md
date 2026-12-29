This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

Build: `blood build` needs Clang 16+ and MSVC/Windows SDK on this machine. LLVM 21.1.8 lives at `%LOCALAPPDATA%\llvm\clang+llvm-21.1.8-x86_64-pc-windows-msvc`; build with `BLOOD_CC=<that>\bin\clang.exe blood build`. Tests mostly run without clang via `blood test --engine vm`, but the Discogs stub test (`dg_lookup`) needs host services and is refused on the VM — run `BLOOD_CC=<that>\bin\clang.exe blood test` for the full suite.

If `blood` is not on PATH in a shell, it is installed at `%LOCALAPPDATA%\Programs\Blood\bin\blood.exe` on this machine.
