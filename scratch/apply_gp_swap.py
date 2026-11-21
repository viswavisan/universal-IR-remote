with open('pcb_design_v2.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update GP3 lead in b1_backSolderLines
old_gp3 = "{ fromCol: 'F', fromRow: 14, toCol: 'F', toRow: 26, from: 'F14', to: 'F26', net: 'Row 26', color: ROW_COLOR, desc: 'Pico Pin 5 GP3 Lead ➔ Row 26 (F14 ➔ F26) [Backside - Red]' },"
new_gp3 = "{ fromCol: 'F', fromRow: 14, toCol: 'F', toRow: 62, from: 'F14', to: 'F62', net: 'Row 62', color: ROW_COLOR, desc: 'Pico Pin 5 GP3 Lead ➔ Row 62 (F14 ➔ F62) [Backside - Red]' },"
assert old_gp3 in content, 'old_gp3 not found'
content = content.replace(old_gp3, new_gp3)

# 2. Update GP11 lead in b1_backSolderLines
old_gp11 = """{ fromCol: 'P', fromRow: 14, toCol: 'P', toRow: 17, from: 'P14', to: 'P17', net: 'Row 62', color: ROW_COLOR, desc: 'Pico Pin 15 GP11 Lead (P14 ➔ P17) [Backside - Red]' },
      { fromCol: 'P', fromRow: 17, toCol: 'Q', toRow: 17, from: 'P17', to: 'Q17', net: 'Row 62', color: ROW_COLOR, desc: 'Row 62 Jog (P17 ➔ Q17) [Backside - Red]' },
      { fromCol: 'Q', fromRow: 17, toCol: 'Q', toRow: 62, from: 'Q17', to: 'Q62', net: 'Row 62', color: ROW_COLOR, desc: 'Row 62 Corridor Lead (Q17 ➔ Q62) [Backside - Red]' }"""
new_gp11 = """{ fromCol: 'P', fromRow: 14, toCol: 'P', toRow: 17, from: 'P14', to: 'P17', net: 'Row 26', color: ROW_COLOR, desc: 'Pico Pin 15 GP11 Lead (P14 ➔ P17) [Backside - Red]' },
      { fromCol: 'P', fromRow: 17, toCol: 'Q', toRow: 17, from: 'P17', to: 'Q17', net: 'Row 26', color: ROW_COLOR, desc: 'Row 26 Jog (P17 ➔ Q17) [Backside - Red]' },
      { fromCol: 'Q', fromRow: 17, toCol: 'Q', toRow: 26, from: 'Q17', to: 'Q26', net: 'Row 26', color: ROW_COLOR, desc: 'Row 26 Corridor Lead (Q17 ➔ Q26 from Pico Pin 15 GP11) [Backside - Red]' }"""
if old_gp11 not in content:
    old_gp11 = old_gp11.replace('\n', '\r\n')
    new_gp11 = new_gp11.replace('\n', '\r\n')
assert old_gp11 in content, 'old_gp11 not found'
content = content.replace(old_gp11, new_gp11)

# 3. Update rowFeedPads
old_feed = "26: ['F26'],"
new_feed = "26: ['Q26'],"
assert old_feed in content, 'old_feed not found'
content = content.replace(old_feed, new_feed)

old_feed62 = "62: ['Q62']"
new_feed62 = "62: ['F62']"
if old_feed62 in content:
    content = content.replace(old_feed62, new_feed62)

# 4. Update Set 8 front row wire pads
old_pads8 = "pads: ['C62', 'J62', 'Q62', 'T62'],"
new_pads8 = "pads: ['C62', 'F62', 'J62', 'T62'],"
assert old_pads8 in content, 'old_pads8 not found'
content = content.replace(old_pads8, new_pads8)

# 5. Update extraJoints
old_extra = "'F26', 'Q20', 'L44', 'K50', 'P17', 'Q17', 'Q62'"
new_extra = "'Q20', 'L44', 'K50', 'P17', 'Q17', 'Q26', 'F62'"
assert old_extra in content, 'old_extra not found'
content = content.replace(old_extra, new_extra)

with open('pcb_design_v2.html', 'w', encoding='utf-8') as f:
    f.write(content)

print('All 5 replacements applied successfully!')
