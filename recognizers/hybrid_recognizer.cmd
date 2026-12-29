@echo off
rem Windows convenience wrapper because bloodtag's CLI recognizer hook accepts
rem one executable path but no separate argument list.
python "%~dp0hybrid_recognizer.py" %*
