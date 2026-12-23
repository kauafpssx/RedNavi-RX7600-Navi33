# AIR/SPIR-V: próximo componente, ainda não incluído

O tradutor público [metal2vulkan](https://github.com/steelbrain/metal2vulkan) entende AIR e oferece reflexão de recursos. O fork público [NullMoth](https://github.com/nullmoth/nvidia-macos-driver/tree/main/translator) inclui um wrapper Rust/C, mas exporta funções `nvmtl_translate*`, não as funções `rn_air_*` que o RedNavi carrega. Uma dylib desse fork não é substituta direta.

O contrato do RedNavi está em `RedNaviMTL/rn_air.h`. O carregador exige `rn_air_translate_stage` e `rn_air_free` e procura funções adicionais para function constants, threadgroup memory, argument buffers e stitching. O resultado precisa ser SPIR-V com o layout de descriptors, push constants e reflexão esperado pelo `rn_vk`. `rn_air_abi.h` descreve layouts de **68/4432 bytes** (atual) e **60/3920 bytes** (legado). Um adaptador público terá de confirmar esses layouts e ownership da memória, não apenas renomear símbolos.

Próximas validações, separadas do teste Vulkan compute:

1. Fixar commit/licença do tradutor público escolhido e criar adaptador para os símbolos `rn_air_*`.
2. Testar tamanho e offsets das estruturas em x86_64, `dlsym` de todos os símbolos necessários e liberação de memória.
3. Traduzir metallibs reais de compute e vertex/fragment; verificar SPIR-V, bindings, function constants e shaders que o WindowServer usa.
4. Só então empacotar a dylib e testar Metal numa RX 7600 física. Composição pelo WindowServer exige ainda validação do `IOAcceleratorFamily2` no Tahoe 25G450 e apresentação estável pela única GPU.

Este pacote não declara Metal funcional e não contém tradutor AIR. Sua ausência **não bloqueia `vulkaninfo` nem `vk_dispatch`**.
