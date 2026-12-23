#!/bin/bash
set -u
BASE="$(cd "$(dirname "$0")" && pwd)"
OUT="$BASE/Logs/Vulkan-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT" || { echo 'ERRO: não foi possível gravar logs no pendrive.'; exit 1; }
exec > >(tee "$OUT/execucao.log") 2>&1
echo 'RedNavi RX 7600 — teste Vulkan compute'
if [ "$(sw_vers -buildVersion 2>/dev/null)" != '25G450' ] || [ "$(uname -r)" != '25.6.0' ]; then
  echo 'BLOQUEIO: build/Darwin diferente de 25G450/25.6.0.'; exit 2
fi
if [ ! -x "$BASE/bin/vulkaninfo" ] || [ ! -x "$BASE/bin/vk_dispatch" ] || [ ! -f "$BASE/lib/rn_icd.json" ]; then
  echo 'BLOQUEIO: pacote Vulkan incompleto.'; exit 2
fi
if ! ioreg -r -c RedNaviProbe -l -w0 2>/dev/null | grep -q RedNaviProbe; then
  echo 'BLOQUEIO: RedNaviProbe não está carregado. Nenhum kext será instalado por este script.'; exit 2
fi
export VK_ICD_FILENAMES="$BASE/lib/rn_icd.json"
export DYLD_LIBRARY_PATH="$BASE/lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
echo "ICD: $VK_ICD_FILENAMES"
"$BASE/bin/vulkaninfo" --summary > "$OUT/vulkaninfo.txt" 2>&1
RC=$?
cat "$OUT/vulkaninfo.txt"
if [ "$RC" -ne 0 ] || ! grep -q '0x7480' "$OUT/vulkaninfo.txt"; then
  echo 'BLOQUEIO: Vulkaninfo não confirmou a RX 7600 (1002:7480).'; exit 2
fi
"$BASE/bin/vk_dispatch" 1 > "$OUT/vk_dispatch.txt" 2>&1
RC=$?
cat "$OUT/vk_dispatch.txt"
if [ "$RC" -ne 0 ]; then
  echo 'FALHA: dispatch Vulkan não passou.'; exit "$RC"
fi
echo 'PASSOU: Vulkan compute executou no dispositivo detectado. Isso não demonstra Metal nem aceleração do desktop.'
echo 'Testes gráficos e de apresentação permanecem manuais e exigem avaliação de vídeo antes de rodar com esta GPU única.'
