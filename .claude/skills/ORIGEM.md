# Skills de terceiros

Cópias com a licença de cada autor (MIT ou Apache 2.0) na própria pasta. Não editar: as regras do projeto ficam no CLAUDE.md.

| Skills | Origem | Versão | Commit |
| --- | --- | --- | --- |
| `ponytail` e `ponytail-*` (7) | <https://github.com/DietrichGebert/ponytail> | 5.4.0 | `4b36f09c2754e7663f93afe1ee8b79b684e59356` |
| Superpowers (15: `brainstorming`, `writing-plans`, `test-driven-development`...) | <https://github.com/obra/superpowers> | 7.1.0 | `522986dabe61efd8bee711a6ffe30df679cf6195` |
| `frontend-design`, `canvas-design` | <https://github.com/anthropics/skills> | sem número | `719bc4d770751e89b8937629f83a2f87bcdef070` |
| `taste-skill`, `taste-copywriting` | <https://github.com/Leonxlnx/taste-skill> | 2.6 | `033b4aa63209158a6a8dd90c8a20bc2e782efbca` |
| `brandkit` | <https://github.com/Leonxlnx/imagegen-skills> | sem número | `beb16b0d0f4dae9a6f5cb04ea41e97b93a54ab8e` |
| `impeccable` (o `animate` é `reference/animate.md`) | <https://github.com/pbakaus/impeccable> | 4.13.22 | `98b3a9d307d5e2477bac5fba66b557c8728bf3ad` |
| `shader-dev` (luz, vidro e ruído em WebGL) | <https://github.com/MiniMax-AI/skills> | 1.0 | `02853d885acb1abc157477ce00c4d98a8ed14a71` |
| `remotion-best-practices` (só neste computador) | <https://github.com/remotion-dev/skills> | 4.0.553 | `82b4a2d87e24bab5384976b91a8aa2ed3da4162a` |

`proxima-fase` e `red-test` são do próprio projeto.

Só a pasta `skills/` de cada um foi copiada. Os programas que os plugins rodam a cada sessão (hooks), o quadro de tarefas e a barra de status do Ponytail ficaram de fora: quem liga as skills é o CLAUDE.md. Onde uma skill diz `superpowers:nome`, use `nome`.

Skills de design (30/12/2026): vieram só os textos de orientação. Ficaram de fora:

- `taste-skill`: os programas, a biblioteca e os exemplos (120 MB), e o `hooks` do cabeçalho do SKILL.md, que rodaria um programa ao fim de cada resposta. É a única linha alterada.
- `impeccable`: o programa `scripts/impeccable`, que baixa um executável e consulta o site do autor. O próprio SKILL.md diz o que fazer sem ele ("Launcher unavailable"): ler o docs/design/DESIGN.md e seguir.
- `shader-dev` (31/12/2026): das 36 técnicas vieram as 8 que servem ao radar; os links das outras no SKILL.md não abrem aqui. A pasta `reference/` também ficou de fora.
- `canvas-design`: a pasta de fontes (5,6 MB). O site tem a fonte dele.
- `remotion-best-practices`: está no `.gitignore`, porque a licença da Remotion não deixa claro que se pode republicar os textos. Para trazer de volta, copiar `skills/remotion-best-practices` do commit da tabela.

Para atualizar: baixar a versão nova, ler o que mudou, substituir as pastas e corrigir a tabela.
