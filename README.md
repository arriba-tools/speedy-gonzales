# speedy-gonzales marketplace

Claude Code marketplace plugin that speeds up everyday dev workflows.

## Installation

```bash
/plugin marketplace add arriba-tools/speedy-gonzales
/plugin install arriba@speedy-gonzales
```

## Commands

| Command | Description |
|---------|-------------|
| `/comment-cleanup` | Walk through changed comments and pick a writing variation |

## Skills

| Skill | Description |
|-------|-------------|
| `/diagram` | House style and grid-layout primitives for Python-rendered SVG and ASCII diagrams |
| `/extract-asm` | Extract function assembly from an object or assembly file |
| `/graph-data` | House style and shared SVG primitives for Python-rendered data graphs |

## Requirements

- Python 3 - `/diagram` and `/graph-data`
- `objdump` or `llvm-objdump` - `/extract-asm`
