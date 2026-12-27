This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

Build: `blood build` needs Clang 16+ and MSVC/Windows SDK on this machine. LLVM 21.1.8 lives at `%LOCALAPPDATA%\llvm\clang+llvm-21.1.8-x86_64-pc-windows-msvc`; build with `BLOOD_CC=<that>\bin\clang.exe blood build`. Tests run without clang via `blood test --engine vm`.
