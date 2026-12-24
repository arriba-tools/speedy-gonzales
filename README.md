# speedy-gonzales marketplace

Claude Code marketplace plugin that speeds up everyday dev workflows.

## Installation

```bash
/plugin marketplace add arriba-tools/speedy-gonzales
/plugin install arriba@speedy-gonzales
```

## Skills

| Skill | Description |
|-------|-------------|
| `/diagram` | House style and grid-layout primitives for Python-rendered SVG and ASCII diagrams |
| `/extract-asm` | Extract function assembly from an object or assembly file |
| `/graph-data` | House style and shared SVG primitives for Python-rendered data graphs |
| `/hc` | Run commands, files and terminals here and on other machines with hc (herdr-core) |

## Requirements

- Python 3 - `/diagram` and `/graph-data`
- `objdump` or `llvm-objdump` - `/extract-asm`
- `hc` (herdr-core) - `/hc`
