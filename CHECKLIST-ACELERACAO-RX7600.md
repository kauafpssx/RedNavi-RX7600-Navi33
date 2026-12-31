# Checklist de aceleracao da RX 7600

Alvo: macOS Tahoe 25G450, Ryzen 5 5600, RX 7600 como GPU unica, DisplayPort.

**Progresso do objetivo final: 35%**

A porcentagem conta oito marcos de peso igual. Tres tem evidencia fisica anterior de framebuffer/DisplayPort, inicializacao Navi33 e Vulkan compute/render. Como o pendrive foi reconstruido e o estado de boot mudou desde esses testes, esses marcos precisam ser reconfirmados antes de contar como base atual. Nenhum marco de Metal ou desktop estavel foi concluido.

## Estado desta branch experimental

- [x] Branch separada exp/upstream-navi33-runtime-25g450, baseada no upstream fixo 3324346cc99712ba15c59d42faa34243291b05c0.
- [x] Branch existente preservada. A EFI funcional nao foi alterada.
- [x] Upstream ja contem implementacao Navi33 e DisplayPort. O workflow compila os componentes desse commit sem portar em massa as alteracoes do fork.
- [x] Workflow macOS Intel criado e publicado. Commit e193b193f6984e14428322609add30a1edbbee9d.
- [x] Firmware Navi33 baixado do tag fixo 20261019 e verificado contra ci/firmware-20261019.sha256.
- [x] Compilacao upstream dos kexts e suíte make test concluidas com sucesso no Actions.
- [~] Compilacao do tradutor runtime rn-m2rt em andamento no Actions. O Cargo ainda precisa resolver dependencias Git e crates.
- [ ] Plugin runtime e executaveis de teste Metal compilados.
- [ ] Auditoria final de Mach-O, UUIDs, dependencias dinamicas, hashes e assinaturas estruturais.
- [ ] Pacote completo com RADV, LLVM, AIR/SPIR-V e dependencias compativeis. O artefato atual ainda nao e pacote completo.

## O que foi aprendido do upstream

- RedNaviMTL/rt/ e o plugin runtime mais novo. A documentacao relata WindowServer e apps em RX 7800 XT com macOS 26.7.3.
- A mesma documentacao diz que RX 7600 e RX 7700 XT ainda nao foram testadas com esse runtime.
- PR #58 documenta RX 7600 com Metal/WindowServer em 26.6.2 e RADV otimizado. PR #59 descreve Firefox/OpenGL na RX 7600 e nao foi incorporada ao main.
- PR #45 relata RX 7600 por HDMI. Isso nao comprova DisplayPort com GPU unica no nosso sistema.
- O runtime usa rn-m2rt do repositorio rn-air2spirv e RADV. Um plugin compilado sem esses componentes nao valida a cadeia.
- A tentativa anterior carregou o bundle legado ad hoc e o WindowServer rejeitou Library Validation por ausencia de Team ID/plataforma. Nenhuma alteracao de SIP, AMFI, assinatura ou outra protecao faz parte deste trabalho. Validacao de CI nao remove essa barreira.

## Marcos para chegar ao objetivo

1. [x] Evidencia anterior de framebuffer e DP ativos com RedNavi.
2. [x] Evidencia anterior de ladder Navi33 e Vulkan compute/graphics na placa fisica.
3. [x] Base upstream fixada e build/testes kext no CI.
4. [ ] Runtime Metal montado com versoes coerentes de rn-m2rt, RADV, LLVM e AIR/SPIR-V, com referencias relocaveis auditadas.
5. [ ] Testes isolados MetalDevice, compute, render offscreen e IOSurface em runner sem GPU, quando suportados pelo teste.
6. [ ] Os mesmos testes passam com RADV na RX 7600 fisica.
7. [ ] WindowServer e composicao estaveis por DisplayPort na RX 7600 como unica GPU.
8. [ ] Repeticao de boots e estabilidade prolongada. 240 Hz fica como validacao final independente.

## Proximo passo concreto

Aguardar o workflow atual terminar. Se o Cargo passar, verificar a etapa do plugin e auditoria. Depois construir e validar a cadeia RADV e dependencias como pacote unico. Testes de runtime com RADV e WindowServer exigem macOS fisico e nao sao provados pelo CI generico.

## Referencias

- [Upstream RedNavi fixado](https://github.com/rednavi-devs/RedNavi/tree/3324346cc99712ba15c59d42faa34243291b05c0)
- [Runtime plugin e limitacoes](https://github.com/rednavi-devs/RedNavi/blob/3324346cc99712ba15c59d42faa34243291b05c0/docs/RUNTIME_PLUGIN.md)
- [PR #45](https://github.com/rednavi-devs/RedNavi/pull/45)
- [PR #58](https://github.com/rednavi-devs/RedNavi/pull/58)
- [PR #59](https://github.com/rednavi-devs/RedNavi/pull/59)
