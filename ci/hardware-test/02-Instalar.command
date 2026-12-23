#!/bin/bash
set -u
BASE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$BASE/Logs" || exit 1
LOG="$BASE/Logs/instalacao-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee "$LOG") 2>&1
echo 'RedNavi RX 7600 — instalação'
echo 'Este pacote NÃO está autorizado para instalação no macOS.'
echo 'Bloqueios: ABI IOAcceleratorFamily2 do Tahoe 25G450 não validada; SIP permanece ativado; tradutor AIR/SPIR-V ausente para Metal.'
echo 'O teste Vulkan compute não depende do tradutor AIR, mas precisa do kext RedNavi carregado em uma configuração de boot experimental validada separadamente.'
echo 'Execute 01-Verificar.command e traga a pasta Logs/ABI-* para análise. Nenhuma alteração foi feita.'
exit 2
