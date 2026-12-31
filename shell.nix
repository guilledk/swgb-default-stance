# Analysis shell for the default-stance mod: radare2, plus Python with capstone + pefile.
#   nix-shell --run 'python3 tools/<script>.py ...'
{ pkgs ? import <nixpkgs> { } }:
pkgs.mkShell {
  nativeBuildInputs = [
    pkgs.radare2
    (pkgs.python3.withPackages (p: [ p.capstone p.pefile ]))
  ];
}
