# Recuperação se não houver vídeo ou boot

O pacote atual não instala kexts nem altera o boot. Estas instruções servem para um **teste experimental posterior**, caso ele falhe.

1. Desligue o PC. Inicie pelo pendrive/EFI funcional que já permitia o Tahoe com vídeo GOP, sem selecionar uma EFI experimental. Mantenha somente o monitor na saída conhecida. Se o macOS abrir, copie `Logs/ABI-*` e qualquer log do teste antes de mudar algo.
2. Se o sistema não iniciar, abra o macOS Recovery pela EFI funcional. Em **Utilitários > Terminal**, use `diskutil apfs list` para identificar os volumes *System* e *Data* do Tahoe. Confirme os nomes e pontos de montagem antes de qualquer remoção.
3. Se uma versão futura tiver instalado kexts RedNavi em `/Library/Extensions`, retire **somente** os quatro bundles `RedNavi.kext`, `RedNaviFB.kext`, `RedNaviAccel.kext` e `RedNaviAccel2.kext` do volume Data identificado, preservando-os em uma pasta de backup fora de `/Library/Extensions`. A Auxiliary Kernel Collection deve então ser reconstruída para o volume macOS correto com `kmutil`; consulte `kmutil install --help` no Recovery dessa instalação. Não remova kexts da Apple nem apague a coleção manualmente.
4. Se a falha começou com uma EFI experimental, remova essa mídia e volte a iniciar pela EFI funcional. Não altere SIP/NVRAM para tentar reparar uma falha de vídeo sem identificar a causa.

Como os caminhos APFS mudam conforme o nome e o estado de montagem dos volumes, **não há comando de exclusão automática** neste pacote. Registre a saída de `diskutil apfs list` e peça revisão do plano antes de mexer no volume se não tiver certeza. A EFI em `H:\EFI` não é modificada por nenhum script deste pacote.
