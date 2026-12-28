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

## Requirements

- Python 3 - `/diagram` and `/graph-data`
- Chrome, Chromium, or Edge - checking what `/diagram` and `/graph-data` draw
- [gh-arriba](https://github.com/arriba-tools/gh-arriba) - attaching a graph on GitHub, optional
- `objdump` or `llvm-objdump` - `/extract-asm`

## Development

`skills/graph-data/arriba_charts` comes from [charts](https://github.com/arriba-tools/charts).
Change it there, and copy in the new release:

```bash
gh release download -R arriba-tools/charts -p arriba_charts.zip -D /tmp --clobber
unzip -o /tmp/arriba_charts.zip -d skills/graph-data
```
