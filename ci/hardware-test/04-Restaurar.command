#!/bin/bash
set -u
BASE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$BASE/Logs" || exit 1
LOG="$BASE/Logs/restauracao-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee "$LOG") 2>&1
echo 'RedNavi RX 7600 — restauração'
echo 'Este pacote não instala kexts nem altera EFI, SIP ou NVRAM. Não há mudanças deste pacote para desfazer.'
echo 'Se outro teste deixou o macOS sem vídeo ou sem boot, leia RECOVERY.md a partir de outro computador e inicie pelo Recovery/EFI funcional.'
echo 'Nenhuma alteração foi feita.'
