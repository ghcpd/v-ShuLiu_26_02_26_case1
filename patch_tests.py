from pathlib import Path

p = Path('tests/test_prettytable.py')
text = p.read_text(encoding='utf-8').splitlines(keepends=True)
new_lines = []
i = 0
while i < len(text):
    line = text[i]
    if line.lstrip().startswith('@pytest.mark.parametrize'):
        # gather entire decorator block accounting for nested parentheses
        block = []
        depth = 0
        while i < len(text):
            l = text[i]
            block.append(l)
            depth += l.count('(') - l.count(')')
            i += 1
            if depth <= 0:
                break
        block_text = ''.join(block)
        if 'pytest.lazy_fixture' in block_text:
            # replace lazy fixtures
            new_block_text = block_text.replace('pytest.lazy_fixture("', '"').replace('")', '"')
            block_lines = new_block_text.splitlines(keepends=True)
            # insert indirect=True before final closing parenthesis of decorator
            for idx in range(len(block_lines) - 1, -1, -1):
                if block_lines[idx].strip() == ')':
                    block_lines.insert(idx, '        indirect=True,\n')
                    break
            new_lines.extend(block_lines)
        else:
            new_lines.extend(block)
    else:
        new_lines.append(line)
        i += 1

p.write_text(''.join(new_lines), encoding='utf-8')
print('Rewrite complete')
