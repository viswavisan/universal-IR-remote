with open('pcb_design_v2.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. 67 -> 65 rows
html = html.replace('22×67', '22×65')
html = html.replace('22x67', '22x65')
html = html.replace('const ROWS = 67;', 'const ROWS = 65;')
html = html.replace('64× 4.5×4.5mm Tactile Buttons (3×2 holes)', '51× 4.5×4.5mm Tactile Buttons (13 buttons removed)')
html = html.replace('64 Buttons (3×2 Holes)', '51 Buttons (3×2 Holes)')
html = html.replace('Rows 1-67 total (67 rows of holes)', 'Rows 1-65 total (65 rows of holes)')
for c in ['B', 'D', 'G', 'I', 'N', 'P', 'S', 'U']:
    html = html.replace(f'{c}67', f'{c}65')

# 2. Tactile button matrix definition & overrides:
old_matrix_header = """    // -------------------------------------------------------------
    // 3. 3x2 HOLES TACTILE BUTTON KEYPAD MATRIX (64 BUTTONS: Rows 18 to 65)
    // -------------------------------------------------------------
    const SETS_COUNT = 8;"""

new_matrix_header = """    // -------------------------------------------------------------
    // 3. 3x2 HOLES TACTILE BUTTON KEYPAD MATRIX (51 Buttons: Rows 18 to 65)
    // -------------------------------------------------------------
    const REMOVED_BUTTONS = new Set([45, 46, 47, 48, 49, 51, 52, 56, 57, 59, 60, 62, 63]);
    const SETS_COUNT = 8;"""

html = html.replace(old_matrix_header, new_matrix_header)

old_col_pairs = """    const BUTTON_COL_PAIRS = [
      { left: 'C', right: 'E', center: 'D' }, // Button Col 0 (Cols C..E: 3 holes wide)
      { left: 'H', right: 'J', center: 'I' }, // Button Col 1 (Cols H..J: 3 holes wide)
      { left: 'M', right: 'O', center: 'N' }, // Button Col 2 (Cols M..O: 3 holes wide)
      { left: 'R', right: 'T', center: 'S' }  // Button Col 3 (Cols R..T: 3 holes wide)
    ];"""

new_col_pairs = """    const BUTTON_COL_PAIRS = [
      { left: 'C', right: 'E', center: 'D' }, // Button Col 0 (Cols C..E: 3 holes wide)
      { left: 'H', right: 'J', center: 'I' }, // Button Col 1 (Cols H..J: 3 holes wide)
      { left: 'M', right: 'O', center: 'N' }, // Button Col 2 (Cols M..O: 3 holes wide)
      { left: 'R', right: 'T', center: 'S' }  // Button Col 3 (Cols R..T: 3 holes wide)
    ];
    // D-Pad / Nav Cluster: Offset Buttons 50, 53, 54, 55, 58 by 2 holes right (50 @ J52..L53; 53, 54, 55 @ Rows 56–57)
    const BUTTON_COL_OVERRIDES = {
      50: { left: 'J', right: 'L', center: 'K', top: 52, bottom: 53 }, // Offset 2 holes right & 2 rows up (J52..L53) [Up]
      53: { left: 'E', right: 'G', center: 'F', top: 56, bottom: 57 }, // Offset 2 holes right & 1 row up (E56..G57) [Left]
      54: { left: 'J', right: 'L', center: 'K', top: 56, bottom: 57 }, // Offset 2 holes right & 1 row up (J56..L57) [OK / Center]
      55: { left: 'O', right: 'Q', center: 'P', top: 56, bottom: 57 }, // Offset 2 holes right & 1 row up (O56..Q57) [Right]
      58: { left: 'J', right: 'L', center: 'K' }                        // Offset 2 holes right (H..J ➔ J..L) [Down]
    };

    function getButtonColPair(btnIdx, defaultColPair) {
      return BUTTON_COL_OVERRIDES[btnIdx] || defaultColPair;
    }"""

html = html.replace(old_col_pairs, new_col_pairs)

# 3. Solder tracks loop for sets 0 to 7:
old_loop_body = """      // Backside Vertical Inter-button Jumpers (Cols C, H, O, T connecting uBot ➔ lTop - RED):
      b1_backSolderLines.push(
        { fromCol: 'C', fromRow: uBot, toCol: 'C', toRow: lTop, from: `C${uBot}`, to: `C${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 0 Jumper (C${uBot} ➔ C${lTop}) [Backside - Red]` },
        { fromCol: 'H', fromRow: uBot, toCol: 'H', toRow: lTop, from: `H${uBot}`, to: `H${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 1 Jumper (H${uBot} ➔ H${lTop}) [Backside - Red]` },
        { fromCol: 'O', fromRow: uBot, toCol: 'O', toRow: lTop, from: `O${uBot}`, to: `O${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 2 Jumper (O${uBot} ➔ O${lTop}) [Backside - Red]` },
        { fromCol: 'T', fromRow: uBot, toCol: 'T', toRow: lTop, from: `T${uBot}`, to: `T${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 3 Jumper (T${uBot} ➔ T${lTop}) [Backside - Red]` }
      );
    }"""

new_loop_body = """      if (s < 5) {
        // Sets 1 to 5 (Buttons 1 to 40): Standard matrix layout
        b1_backSolderLines.push(
          { fromCol: 'C', fromRow: uBot, toCol: 'C', toRow: lTop, from: `C${uBot}`, to: `C${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 0 Jumper (C${uBot} ➔ C${lTop}) [Backside - Red]` },
          { fromCol: 'H', fromRow: uBot, toCol: 'H', toRow: lTop, from: `H${uBot}`, to: `H${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 1 Jumper (H${uBot} ➔ H${lTop}) [Backside - Red]` },
          { fromCol: 'O', fromRow: uBot, toCol: 'O', toRow: lTop, from: `O${uBot}`, to: `O${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 2 Jumper (O${uBot} ➔ O${lTop}) [Backside - Red]` },
          { fromCol: 'T', fromRow: uBot, toCol: 'T', toRow: lTop, from: `T${uBot}`, to: `T${lTop}`, net: `Row ${busRow}`, color: ROW_COLOR, desc: `Set ${s + 1} Col 3 Jumper (T${uBot} ➔ T${lTop}) [Backside - Red]` }
        );
      } else if (s === 5) {
        // Set 6 (Buttons 41–44 upper active @ Row 48–49, Buttons 45–48 removed to create D-Pad margin)
        // Vertical jumpers connecting Row 50 bus to upper buttons:
        b1_backSolderLines.push(
          { fromCol: 'C', fromRow: 49, toCol: 'C', toRow: 50, from: 'C49', to: 'C50', net: 'Row 50', color: ROW_COLOR, desc: 'Set 6 Button 41 Row Jumper (C49 ➔ C50) [Backside - Red]' },
          { fromCol: 'H', fromRow: 49, toCol: 'H', toRow: 50, from: 'H49', to: 'H50', net: 'Row 50', color: ROW_COLOR, desc: 'Set 6 Button 42 Row Jumper (H49 ➔ H50) [Backside - Red]' },
          { fromCol: 'O', fromRow: 49, toCol: 'O', toRow: 50, from: 'O49', to: 'O50', net: 'Row 50', color: ROW_COLOR, desc: 'Set 6 Button 43 Row Jumper (O49 ➔ O50) [Backside - Red]' },
          { fromCol: 'T', fromRow: 49, toCol: 'T', toRow: 50, from: 'T49', to: 'T50', net: 'Row 50', color: ROW_COLOR, desc: 'Set 6 Button 44 Row Jumper (T49 ➔ T50) [Backside - Red]' }
        );
      } else if (s === 6) {
        // Set 7 (D-Pad Nav Cluster: Button 50 [Up @ J52..L53]; Buttons 53, 54, 55 [Left, OK, Right @ Rows 56–57])
        // Upper tap (Button 50 @ J52..L53): Rail G (GP5) ➔ J52
        b1_backSolderLines.push(
          { fromCol: 'G', fromRow: 52, toCol: 'J', toRow: 52, from: 'G52', to: 'J52', net: 'Col G', color: COL_COLOR, desc: 'Set 7 Button 50 Upper Tap (G52 ➔ J52) [Backside - Green]' }
        );

        // Lower taps (at Row 57):
        // Button 53 (@ E56..G57): Rail D (GP2) ➔ E57
        // Button 54 (@ J56..L57): Rail I (GP6) ➔ J57
        // Button 55 (@ O56..Q57): Terminal O57 ➔ Rail P (GP10 @ P57)
        b1_backSolderLines.push(
          { fromCol: 'D', fromRow: 57, toCol: 'E', toRow: 57, from: 'D57', to: 'E57', net: 'Col D', color: COL_COLOR, desc: 'Set 7 Button 53 Lower Tap (D57 ➔ E57) [Backside - Green]' },
          { fromCol: 'I', fromRow: 57, toCol: 'J', toRow: 57, from: 'I57', to: 'J57', net: 'Col I', color: COL_COLOR, desc: 'Set 7 Button 54 Lower Tap (I57 ➔ J57) [Backside - Green]' },
          { fromCol: 'O', fromRow: 57, toCol: 'P', toRow: 57, from: 'O57', to: 'P57', net: 'Col P', color: COL_COLOR, desc: 'Set 7 Button 55 Lower Tap (O57 ➔ P57) [Backside - Green]' }
        );

        // Vertical jumper connecting Button 50 to Row 56 bus:
        // Buttons 53, 54, 55 have top terminals directly seated on Row 56 (E56, J56, O56).
        // Button 50 bottom terminal (J53) connects to Row 56 bus & Button 54 @ J56.
        b1_backSolderLines.push(
          { fromCol: 'J', fromRow: 53, toCol: 'J', toRow: 56, from: 'J53', to: 'J56', net: 'Row 56', color: ROW_COLOR, desc: 'Set 7 Button 50 to Row 56 Bus Jumper (J53 ➔ J56) [Backside - Red]' }
        );

        b1_frontRowWires.push({
          setIdx: 7,
          net: 'Row 56',
          row: 56,
          color: ROW_COLORS[6],
          fromCol: 'E',
          toCol: 'O',
          pads: ['E56', 'F56', 'J56', 'O56'],
          desc: 'Set 7 Front Row Wire (Row 56: E56 ➔ O56) [Top-Side - Red]'
        });
      } else if (s === 7) {
        // Set 8 (D-Pad Down: Button 58 @ J60..L61; Bottom Nav: Button 61 @ C63..E64, Button 64 @ R63..T64)
        // Upper tap (Button 58): Rail G (GP5) ➔ J60
        b1_backSolderLines.push(
          { fromCol: 'G', fromRow: 60, toCol: 'J', toRow: 60, from: 'G60', to: 'J60', net: 'Col G', color: COL_COLOR, desc: 'Set 8 Button 58 Upper Tap (G60 ➔ J60) [Backside - Green]' }
        );

        // Lower taps:
        b1_backSolderLines.push(
          { fromCol: 'C', fromRow: 64, toCol: 'D', toRow: 64, from: 'C64', to: 'D64', net: 'Col D', color: COL_COLOR, desc: 'Set 8 Button 61 Lower Tap (C64 ➔ D64) [Backside - Green]' },
          { fromCol: 'T', fromRow: 64, toCol: 'U', toRow: 64, from: 'T64', to: 'U64', net: 'Col U', color: COL_COLOR, desc: 'Set 8 Button 64 Lower Tap (T64 ➔ U64) [Backside - Green]' }
        );

        // Vertical jumpers connecting Row 62 bus:
        b1_backSolderLines.push(
          { fromCol: 'J', fromRow: 61, toCol: 'J', toRow: 62, from: 'J61', to: 'J62', net: 'Row 62', color: ROW_COLOR, desc: 'Set 8 Button 58 Row Jumper (J61 ➔ J62) [Backside - Red]' },
          { fromCol: 'C', fromRow: 62, toCol: 'C', toRow: 63, from: 'C62', to: 'C63', net: 'Row 62', color: ROW_COLOR, desc: 'Set 8 Button 61 Row Jumper (C62 ➔ C63) [Backside - Red]' },
          { fromCol: 'T', fromRow: 62, toCol: 'T', toRow: 63, from: 'T62', to: 'T63', net: 'Row 62', color: ROW_COLOR, desc: 'Set 8 Button 64 Row Jumper (T62 ➔ T63) [Backside - Red]' }
        );

        b1_frontRowWires.push({
          setIdx: 8,
          net: 'Row 62',
          row: 62,
          color: ROW_COLORS[7],
          fromCol: 'C',
          toCol: 'T',
          pads: ['C62', 'J62', 'Q62', 'T62'],
          desc: 'Set 8 Front Row Wire (Row 62: C62 ➔ T62) [Top-Side - Red]'
        });
      }
    }"""

html = html.replace(old_loop_body, new_loop_body)

# In upper taps of loop: wrap in if (s < 5) and handle s === 5
old_std_taps = """      // Upper button taps into Rail 1 (at row uTop - GREEN):
      b1_backSolderLines.push(
        { fromCol: 'B', fromRow: uTop, toCol: 'C', toRow: uTop, from: `B${uTop}`, to: `C${uTop}`, net: 'Col B', color: COL_COLOR, desc: `Set ${s + 1} Col 0 Upper Tap (B${uTop} ➔ C${uTop}) [Backside - Green]` },
        { fromCol: 'G', fromRow: uTop, toCol: 'H', toRow: uTop, from: `G${uTop}`, to: `H${uTop}`, net: 'Col G', color: COL_COLOR, desc: `Set ${s + 1} Col 1 Upper Tap (G${uTop} ➔ H${uTop}) [Backside - Green]` },
        { fromCol: 'S', fromRow: uTop, toCol: 'T', toRow: uTop, from: `S${uTop}`, to: `T${uTop}`, net: 'Col S', color: COL_COLOR, desc: `Set ${s + 1} Col 3 Upper Tap (S${uTop} ➔ T${uTop}) [Backside - Green]` }
      );
      if (s > 0) {
        b1_backSolderLines.push(
          { fromCol: 'N', fromRow: uTop, toCol: 'O', toRow: uTop, from: `N${uTop}`, to: `O${uTop}`, net: 'Col N', color: COL_COLOR, desc: `Set ${s + 1} Col 2 Upper Tap (N${uTop} ➔ O${uTop}) [Backside - Green]` }
        );
      }

      // Lower button taps from Rail 2 (at row lBot - GREEN):
      b1_backSolderLines.push(
        { fromCol: 'C', fromRow: lBot, toCol: 'D', toRow: lBot, from: `C${lBot}`, to: `D${lBot}`, net: 'Col D', color: COL_COLOR, desc: `Set ${s + 1} Col 0 Lower Tap (C${lBot} ➔ D${lBot}) [Backside - Green]` },
        { fromCol: 'H', fromRow: lBot, toCol: 'I', toRow: lBot, from: `H${lBot}`, to: `I${lBot}`, net: 'Col I', color: COL_COLOR, desc: `Set ${s + 1} Col 1 Lower Tap (H${lBot} ➔ I${lBot}) [Backside - Green]` },
        { fromCol: 'T', fromRow: lBot, toCol: 'U', toRow: lBot, from: `T${lBot}`, to: `U${lBot}`, net: 'Col U', color: COL_COLOR, desc: `Set ${s + 1} Col 3 Lower Tap (T${lBot} ➔ U${lBot}) [Backside - Green]` }
      );
      if (s === 0) {
        b1_backSolderLines.push(
          { fromCol: 'N', fromRow: lBot, toCol: 'O', toRow: lBot, from: `N${lBot}`, to: `O${lBot}`, net: 'Col N', color: COL_COLOR, desc: 'Set 1 Col 2 Lower Tap (N20 ➔ O20) [Backside - Green]' }
        );
      } else {
        b1_backSolderLines.push(
          { fromCol: 'O', fromRow: lBot, toCol: 'P', toRow: lBot, from: `O${lBot}`, to: `P${lBot}`, net: 'Col P', color: COL_COLOR, desc: `Set ${s + 1} Col 2 Lower Tap (O${lBot} ➔ P${lBot}) [Backside - Green]` }
        );
      }"""

new_std_taps = """      if (s < 5) {
        // Sets 1 to 5 (Buttons 1 to 40): Standard matrix taps
        b1_backSolderLines.push(
          { fromCol: 'B', fromRow: uTop, toCol: 'C', toRow: uTop, from: `B${uTop}`, to: `C${uTop}`, net: 'Col B', color: COL_COLOR, desc: `Set ${s + 1} Col 0 Upper Tap (B${uTop} ➔ C${uTop}) [Backside - Green]` },
          { fromCol: 'G', fromRow: uTop, toCol: 'H', toRow: uTop, from: `G${uTop}`, to: `H${uTop}`, net: 'Col G', color: COL_COLOR, desc: `Set ${s + 1} Col 1 Upper Tap (G${uTop} ➔ H${uTop}) [Backside - Green]` },
          { fromCol: 'S', fromRow: uTop, toCol: 'T', toRow: uTop, from: `S${uTop}`, to: `T${uTop}`, net: 'Col S', color: COL_COLOR, desc: `Set ${s + 1} Col 3 Upper Tap (S${uTop} ➔ T${uTop}) [Backside - Green]` }
        );
        if (s > 0) {
          b1_backSolderLines.push(
            { fromCol: 'N', fromRow: uTop, toCol: 'O', toRow: uTop, from: `N${uTop}`, to: `O${uTop}`, net: 'Col N', color: COL_COLOR, desc: `Set ${s + 1} Col 2 Upper Tap (N${uTop} ➔ O${uTop}) [Backside - Green]` }
          );
        }

        b1_backSolderLines.push(
          { fromCol: 'C', fromRow: lBot, toCol: 'D', toRow: lBot, from: `C${lBot}`, to: `D${lBot}`, net: 'Col D', color: COL_COLOR, desc: `Set ${s + 1} Col 0 Lower Tap (C${lBot} ➔ D${lBot}) [Backside - Green]` },
          { fromCol: 'H', fromRow: lBot, toCol: 'I', toRow: lBot, from: `H${lBot}`, to: `I${lBot}`, net: 'Col I', color: COL_COLOR, desc: `Set ${s + 1} Col 1 Lower Tap (H${lBot} ➔ I${lBot}) [Backside - Green]` },
          { fromCol: 'T', fromRow: lBot, toCol: 'U', toRow: lBot, from: `T${lBot}`, to: `U${lBot}`, net: 'Col U', color: COL_COLOR, desc: `Set ${s + 1} Col 3 Lower Tap (T${lBot} ➔ U${lBot}) [Backside - Green]` }
        );
        if (s === 0) {
          b1_backSolderLines.push(
            { fromCol: 'N', fromRow: lBot, toCol: 'O', toRow: lBot, from: `N${lBot}`, to: `O${lBot}`, net: 'Col N', color: COL_COLOR, desc: 'Set 1 Col 2 Lower Tap (N20 ➔ O20) [Backside - Green]' }
          );
        } else {
          b1_backSolderLines.push(
            { fromCol: 'O', fromRow: lBot, toCol: 'P', toRow: lBot, from: `O${lBot}`, to: `P${lBot}`, net: 'Col P', color: COL_COLOR, desc: `Set ${s + 1} Col 2 Lower Tap (O${lBot} ➔ P${lBot}) [Backside - Green]` }
          );
        }
      } else if (s === 5) {
        // Set 6 (Buttons 41–44 upper active @ Row 48–49, Buttons 45–48 removed to create D-Pad margin)
        // Upper taps into Rail 1 (at Row 48 - GREEN):
        b1_backSolderLines.push(
          { fromCol: 'B', fromRow: 48, toCol: 'C', toRow: 48, from: 'B48', to: 'C48', net: 'Col B', color: COL_COLOR, desc: 'Set 6 Button 41 Upper Tap (B48 ➔ C48) [Backside - Green]' },
          { fromCol: 'G', fromRow: 48, toCol: 'H', toRow: 48, from: 'G48', to: 'H48', net: 'Col G', color: COL_COLOR, desc: 'Set 6 Button 42 Upper Tap (G48 ➔ H48) [Backside - Green]' },
          { fromCol: 'N', fromRow: 48, toCol: 'O', toRow: 48, from: 'N48', to: 'O48', net: 'Col N', color: COL_COLOR, desc: 'Set 6 Button 43 Upper Tap (N48 ➔ O48) [Backside - Green]' },
          { fromCol: 'S', fromRow: 48, toCol: 'T', toRow: 48, from: 'S48', to: 'T48', net: 'Col S', color: COL_COLOR, desc: 'Set 6 Button 44 Upper Tap (S48 ➔ T48) [Backside - Green]' }
        );
      }"""

html = html.replace(old_std_taps, new_std_taps)

old_front_wire_push = """      const rowFeedPads = { 20: ['Q20'], 26: ['F26'], 32: ['B32', 'C32'], 38: ['U38', 'T38'], 44: ['L44'] };
      const extraPad = rowFeedPads[busRow] || [];
      const allRowPads = Array.from(new Set([`C${busRow}`, `H${busRow}`, `O${busRow}`, `T${busRow}`, ...extraPad]));

      b1_frontRowWires.push({
        setIdx: s + 1,
        net: `Row ${busRow}`,
        row: busRow,
        color: ROW_COLORS[s],
        fromCol: 'C',
        toCol: 'T',
        pads: allRowPads,
        desc: `Set ${s + 1} Front Row Wire (Row ${busRow}: C${busRow} ➔ T${busRow}) [Top-Side - Red]`
      });"""

new_front_wire_push = """      if (s < 5) {
        const rowFeedPads = { 20: ['Q20'], 26: ['F26'], 32: ['B32', 'C32'], 38: ['U38', 'T38'], 44: ['L44'] };
        const extraPad = rowFeedPads[busRow] || [];
        const allRowPads = Array.from(new Set([`C${busRow}`, `H${busRow}`, `O${busRow}`, `T${busRow}`, ...extraPad]));

        b1_frontRowWires.push({
          setIdx: s + 1,
          net: `Row ${busRow}`,
          row: busRow,
          color: ROW_COLORS[s],
          fromCol: 'C',
          toCol: 'T',
          pads: allRowPads,
          desc: `Set ${s + 1} Front Row Wire (Row ${busRow}: C${busRow} ➔ T${busRow}) [Top-Side - Red]`
        });
      } else if (s === 5) {
        b1_frontRowWires.push({
          setIdx: 6,
          net: 'Row 50',
          row: 50,
          color: ROW_COLORS[5],
          fromCol: 'C',
          toCol: 'T',
          pads: ['C50', 'H50', 'K50', 'O50', 'T50'],
          desc: 'Set 6 Front Row Wire (Row 50: C50 ➔ T50) [Top-Side - Red]'
        });
      }"""

html = html.replace(old_front_wire_push, new_front_wire_push)

# 4. renderBackSolder adjustments:
old_back_solder_loop = """      // 2. All 4 Terminal Solder Joints on Backside for active Buttons
      for (let s = 0; s < SETS_COUNT; s++) {
        const o = 18 + s * 6;
        const uTop = o, uBot = o + 1;
        const busRow = o + 2;
        const lTop = o + 3, lBot = o + 4;

        BUTTON_COL_PAIRS.forEach((colPair) => {
          // 4 corner terminals for upper button (3 cols x 2 rows)
          addSolder(colPair.left, uTop);
          addSolder(colPair.right, uTop);
          addSolder(colPair.left, uBot);
          addSolder(colPair.right, uBot);

          // 4 corner terminals for lower button (3 cols x 2 rows)
          addSolder(colPair.left, lTop);
          addSolder(colPair.right, lTop);
          addSolder(colPair.left, lBot);
          addSolder(colPair.right, lBot);
        });

        // 3. Backside Tap-to-Rail Solder Joints (64 T-junctions)
        // Upper taps into Rails B, G, L, S
        addSolder('B', uTop, 6.2);
        addSolder('G', uTop, 6.2);
        if (s > 0) addSolder('N', uTop, 6.2);
        addSolder('S', uTop, 6.2);

        // Lower taps into Rails D, I, N, U
        addSolder('D', lBot, 6.2);
        addSolder('I', lBot, 6.2);
        if (s === 0) {
          addSolder('N', lBot, 6.2);
        } else {
          addSolder('P', lBot, 6.2);
        }
        addSolder('U', lBot, 6.2);

        // Row bus through-hole solder joints (Cols C, H, O, T at busRow)
        addSolder('C', busRow, 6.2);
        addSolder('H', busRow, 6.2);
        addSolder('O', busRow, 6.2);
        addSolder('T', busRow, 6.2);
      }"""

new_back_solder_loop = """      // 2. All 4 Terminal Solder Joints on Backside for active Buttons
      for (let s = 0; s < SETS_COUNT; s++) {
        const o = 18 + s * 6;
        const uTop = o, uBot = o + 1;
        const busRow = o + 2;
        const lTop = o + 3, lBot = o + 4;

        BUTTON_COL_PAIRS.forEach((colPair, cIdx) => {
          const uBtnIdx = 8 * s + cIdx + 1;
          const lBtnIdx = 8 * s + cIdx + 5;

          if (!REMOVED_BUTTONS.has(uBtnIdx)) {
            const pair = getButtonColPair(uBtnIdx, colPair);
            const rTop = pair.top !== undefined ? pair.top : uTop;
            const rBot = pair.bottom !== undefined ? pair.bottom : uBot;
            addSolder(pair.left, rTop);
            addSolder(pair.right, rTop);
            addSolder(pair.left, rBot);
            addSolder(pair.right, rBot);
          }

          if (!REMOVED_BUTTONS.has(lBtnIdx)) {
            const pair = getButtonColPair(lBtnIdx, colPair);
            const rTop = pair.top !== undefined ? pair.top : lTop;
            const rBot = pair.bottom !== undefined ? pair.bottom : lBot;
            addSolder(pair.left, rTop);
            addSolder(pair.right, rTop);
            addSolder(pair.left, rBot);
            addSolder(pair.right, rBot);
          }
        });

        if (s < 5) {
          // Sets 1 to 5 (Buttons 1 to 40)
          addSolder('B', uTop, 6.2);
          addSolder('G', uTop, 6.2);
          if (s > 0) addSolder('N', uTop, 6.2);
          addSolder('S', uTop, 6.2);

          addSolder('D', lBot, 6.2);
          addSolder('I', lBot, 6.2);
          addSolder(s === 0 ? 'N' : 'P', lBot, 6.2);
          addSolder('U', lBot, 6.2);

          addSolder('C', busRow, 6.2);
          addSolder('H', busRow, 6.2);
          addSolder('O', busRow, 6.2);
          addSolder('T', busRow, 6.2);
        } else if (s === 5) {
          // Set 6 (Buttons 41–44 upper active @ Row 48–49, Buttons 45–48 removed):
          addSolder('B', 48, 6.2);
          addSolder('G', 48, 6.2);
          addSolder('N', 48, 6.2);
          addSolder('S', 48, 6.2);

          addSolder('C', 50, 6.2);
          addSolder('H', 50, 6.2);
          addSolder('O', 50, 6.2);
          addSolder('T', 50, 6.2);
        } else if (s === 6) {
          // Set 7 (D-Pad Nav Cluster: Button 50 [Up @ J52..L53], Buttons 53 [Left], 54 [OK], 55 [Right] @ Rows 56–57):
          addSolder('G', 52, 6.2); // Button 50 Upper Tap to Rail G
          addSolder('D', 57, 6.2); // Button 53 Lower Tap to Rail D
          addSolder('I', 57, 6.2); // Button 54 Lower Tap to Rail I
          addSolder('P', 57, 6.2); // Button 55 Lower Tap to Rail P

          // Row 56 bus joints
          addSolder('E', 56, 6.2); // Button 53 Row feed
          addSolder('J', 56, 6.2); // Buttons 50 & 54 Row feed
          addSolder('O', 56, 6.2); // Button 55 Row feed
        } else if (s === 7) {
          // Set 8 (D-Pad Down: Button 58; Bottom Nav: Buttons 61 & 64):
          addSolder('G', 60, 6.2); // Button 58 Upper Tap to Rail G
          addSolder('D', 64, 6.2); // Button 61 Lower Tap to Rail D
          addSolder('U', 64, 6.2); // Button 64 Lower Tap to Rail U

          addSolder('C', 62, 6.2); // Button 61 Row feed
          addSolder('J', 62, 6.2); // Button 58 Row feed
          addSolder('T', 62, 6.2); // Button 64 Row feed
        }
      }"""

html = html.replace(old_back_solder_loop, new_back_solder_loop)

# 5. renderComponents button rendering:
old_comp_btn_loop = """        BUTTON_COL_PAIRS.forEach((colPair, cIdx) => {
          const uBtnIdx = 8 * s + cIdx + 1; // 1, 2, 3, 4 across upper row
          const lBtnIdx = 8 * s + cIdx + 5; // 5, 6, 7, 8 across lower row

          // Upper button (Covers 3x2 holes from colPair.left..colPair.right and uTop..uBot)
          const pL_u = getCoordPos(colPair.left, uTop);
          const pR_u = getCoordPos(colPair.right, uTop);
          const pTop_u = getCoordPos(colPair.left, uTop);
          const pBot_u = getCoordPos(colPair.left, uBot);
          const midX_u = (pL_u.x + pR_u.x) / 2;
          const midY_u = (pTop_u.y + pBot_u.y) / 2;

          html += renderSingleBtn(uBtnIdx, midX_u, midY_u, pL_u, pR_u, pTop_u, pBot_u);

          // Lower button (Covers 3x2 holes from colPair.left..colPair.right and lTop..lBot)
          const pL_l = getCoordPos(colPair.left, lTop);
          const pR_l = getCoordPos(colPair.right, lTop);
          const pTop_l = getCoordPos(colPair.left, lTop);
          const pBot_l = getCoordPos(colPair.left, lBot);
          const midX_l = (pL_l.x + pR_l.x) / 2;
          const midY_l = (pTop_l.y + pBot_l.y) / 2;

          html += renderSingleBtn(lBtnIdx, midX_l, midY_l, pL_l, pR_l, pTop_l, pBot_l);
        });"""

new_comp_btn_loop = """        BUTTON_COL_PAIRS.forEach((colPair, cIdx) => {
          const uBtnIdx = 8 * s + cIdx + 1; // 1, 2, 3, 4 across upper row
          const lBtnIdx = 8 * s + cIdx + 5; // 5, 6, 7, 8 across lower row

          // Upper button
          if (!REMOVED_BUTTONS.has(uBtnIdx)) {
            const pair = getButtonColPair(uBtnIdx, colPair);
            const rTop = pair.top !== undefined ? pair.top : uTop;
            const rBot = pair.bottom !== undefined ? pair.bottom : uBot;
            const pL_u = getCoordPos(pair.left, rTop);
            const pR_u = getCoordPos(pair.right, rTop);
            const pTop_u = getCoordPos(pair.left, rTop);
            const pBot_u = getCoordPos(pair.left, rBot);
            const midX_u = (pL_u.x + pR_u.x) / 2;
            const midY_u = (pTop_u.y + pBot_u.y) / 2;

            html += renderSingleBtn(uBtnIdx, midX_u, midY_u, pL_u, pR_u, pTop_u, pBot_u);
          }

          // Lower button
          if (!REMOVED_BUTTONS.has(lBtnIdx)) {
            const pair = getButtonColPair(lBtnIdx, colPair);
            const rTop = pair.top !== undefined ? pair.top : lTop;
            const rBot = pair.bottom !== undefined ? pair.bottom : lBot;
            const pL_l = getCoordPos(pair.left, rTop);
            const pR_l = getCoordPos(pair.right, rTop);
            const pTop_l = getCoordPos(pair.left, rTop);
            const pBot_l = getCoordPos(pair.left, rBot);
            const midX_l = (pL_l.x + pR_l.x) / 2;
            const midY_l = (pTop_l.y + pBot_l.y) / 2;

            html += renderSingleBtn(lBtnIdx, midX_l, midY_l, pL_l, pR_l, pTop_l, pBot_l);
          }
        });"""

html = html.replace(old_comp_btn_loop, new_comp_btn_loop)

# 6. Tooltips
old_tooltip = """          let extra = '';
          if (btnNum === '2') extra = ' [LEARN Button: Record/Store IR Signal]';
          if (btnNum === '3') extra = ' [MODE Button: Switch Target Appliance]';"""

new_tooltip = """          let extra = '';
          if (btnNum === '2') extra = ' [LEARN Button: Record/Store IR Signal]';
          if (btnNum === '3') extra = ' [MODE Button: Switch Target Appliance]';
          if (btnNum === '50') extra = ' [D-Pad: UP @ J52 (Offset 2 holes right, 2 rows up)]';
          if (btnNum === '53') extra = ' [D-Pad: LEFT @ E56 (Offset 2 holes right, 1 row up)]';
          if (btnNum === '54') extra = ' [D-Pad: OK / SELECT @ J56 (Offset 2 holes right, 1 row up)]';
          if (btnNum === '55') extra = ' [D-Pad: RIGHT @ O56 (Offset 2 holes right, 1 row up)]';
          if (btnNum === '58') extra = ' [D-Pad: DOWN (Offset 2 holes right)]';"""

html = html.replace(old_tooltip, new_tooltip)

# 7. BOM
html = html.replace('qty: 64,', 'qty: 51,')
html = html.replace('designator: "SW1–SW64",', 'designator: "SW1–SW64 (51 active)",')
html = html.replace(
    'role: "Full 64-button matrix (Buttons 1 to 64)"',
    'role: "51-button matrix (Buttons 1 to 64 with 45–49, 51, 52, 56, 57, 59, 60, 62, 63 removed)"'
)

# Normalize line endings to LF
html = html.replace('\r\n', '\n')

with open('pcb_design_v2.html', 'w', encoding='utf-8') as f:
    f.write(html)

print('Clean state restored successfully!')
