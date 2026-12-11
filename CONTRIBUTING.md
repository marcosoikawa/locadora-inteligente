# Como contribuir com a Locadora Inteligente

Correções, melhorias de documentação e sugestões são bem-vindas. Ao participar,
siga o [Código de Conduta](.github/CODE_OF_CONDUCT.md).

## Reportar um problema ou sugerir uma melhoria

Antes de abrir uma issue, procure relatos semelhantes. Para um erro, descreva o
resultado esperado e o observado, o commit ou versão, o ambiente (sistema
operacional, Python e navegador, se relevante) e os passos para reproduzi-lo.
Use exemplos fictícios e remova dados sensíveis de logs e capturas de tela.

Para uma funcionalidade nova, abra uma issue com o cenário de uso e a proposta
antes de implementar uma mudança grande. Correções pequenas podem seguir
diretamente para um pull request. Vulnerabilidades devem ser comunicadas em
particular, conforme a [Política de Segurança](SECURITY.md).

## Enviar um pull request

1. Faça um fork e crie uma branch para a mudança.
2. Siga a [configuração local](README.md#executar-o-chat-no-windows).
3. Faça uma alteração focada e atualize a documentação e os testes aplicáveis.
   Não inclua `.env`, credenciais, dados de clientes nem logos da pasta `static/logos`.
4. Execute os testes na raiz do projeto:

   ```powershell
   & .\src\locadora-inteligente\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

5. Abra o pull request com uma descrição da mudança, dos testes executados e da
   issue relacionada, se houver.
