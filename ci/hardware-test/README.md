# RedNavi RX 7600 — pacote de teste físico

Este pacote reúne os quatro kexts, o plugin Metal compilado e o RADV do commit `2beaeed0717e79d4d62145dc624f7471471d5126`, o Vulkan Loader, `vulkaninfo`, ICD e cinco testes oficiais. **Não é um instalador pronto para a GPU única.** O plugin Metal ainda não tem tradutor AIR. Nenhum script altera EFI, SIP, NVRAM ou `/Library/Extensions`.

## Uso simples no macOS

1. Abra `01-Verificar.command` com dois cliques. Se o pendrive não executar o arquivo, abra o Terminal, digite `bash ` (com espaço), arraste o arquivo para a janela e pressione Enter. O relatório fica em `Logs/ABI-*` no pendrive. Traga essa pasta ao Windows.
2. Depois que uma configuração de boot experimental separada carregar **RedNaviProbe** e sua ABI for avaliada, abra `03-Testar-Vulkan.command` da mesma forma. Ele roda `vulkaninfo --summary` e `vk_dispatch 1`, salva logs em `Logs/Vulkan-*` e confirma a ID `0x7480` antes do dispatch.
3. `02-Instalar.command` está bloqueado nesta versão: explica os pré requisitos e não modifica o macOS. `04-Restaurar.command` informa o que foi ou não alterado. Se faltar vídeo/boot, use `RECOVERY.md`.

## Etapas e bloqueios reais

| Etapa | Necessário | Estado |
|---|---|---|
| Coleta 25G450 | Tahoe 25G450, pendrive gravável | Pronta; somente leitura |
| Vulkan compute | RedNaviProbe ativo, RADV, loader, ICD, RX 7600 identificada | Binários incluídos; falta carregar o kext por um boot experimental e testar na GPU física |
| Vulkan gráfico/apresentação | Fila gráfica, RedNaviFB e saída desta RX 7600 | Testes incluídos, execução na GPU única ainda não liberada |
| Metal | Tudo acima, `RedNaviAccel2`, plugin e tradutor AIR/SPIR-V compatível | Tradutor ausente; ABI privada 25G450 ainda não validada |
| WindowServer acelerado | Metal estável, IOSurface e apresentação pela RX 7600 | Não validado |

O teste **Vulkan compute não exige** tradutor AIR, plugin Metal ou WindowServer acelerado. Para carregar o kext mantendo o SIP atual, uma possibilidade a avaliar é uma **EFI experimental separada** com injeção pelo OpenCore; ela ainda não foi preparada nem validada para o seu sistema. A EFI funcional permanece como retorno. O método por `/Library/Extensions`/AuxKC envolve requisitos de segurança adicionais e não é executado por este pacote.

`01-Verificar.command` salva versão do sistema, estado SIP, GPU, kexts carregados, propriedades do RedNaviProbe, hash da System Kernel Collection e nomes de símbolos relacionados a IOAccelerator. Esses dados permitem comparar a superfície pública de símbolos com o perfil de 25G429. **Nomes de símbolos e hash não provam os offsets privados**; é necessária análise adicional e validação controlada no 25G450 antes de usar o acelerador.

Os logs podem conter detalhes do computador. Revise-os antes de publicá-los. O manifesto inclui hashes SHA-256, UUIDs, dependências e testes feitos no runner. O runner macOS 15 carregou as bibliotecas com `dlopen` e registrou `vulkaninfo --summary`; ele não possui a RX 7600 e não comprova execução Vulkan nela.
