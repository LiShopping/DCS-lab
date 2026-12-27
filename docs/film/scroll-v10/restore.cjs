'use strict';

// Use only the checked build inputs. Never run a modified build script.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const version = require('./version.json');
const folder = '干湿闭环_滚动样片_v10';
const page = '自进化干湿闭环装备.html';

function matches(file, sha) {
  return fs.statSync(file, {throwIfNoEntry: false})?.isFile() &&
    createHash('sha256').update(fs.readFileSync(file)).digest('hex') === sha;
}

function inside(root, rel) {
  const full = path.resolve(root, rel);
  const diff = path.relative(root, full);
  if (!diff || path.isAbsolute(diff) || diff.split(path.sep)[0] === '..')
    throw Error('无效的项目相对路径');
  return full;
}

function restore() {
  const [, , project, mode] = process.argv;
  if (!project || !['--check', '--restore'].includes(mode))
    throw Error('node restore.cjs <项目根目录> --check 或 --restore');
  const root = fs.realpathSync(project);
  const baseline = inside(root, 'EZY_设备与读出_v10/回退基线/输入');
  const missing = [], chosen = [];
  for (const [name, sha] of Object.entries(version.inputs)) {
    const file = [inside(baseline, name), inside(root, name)].find(p => matches(p, sha));
    if (file) chosen.push({name, file, sha});
    else missing.push(name);
  }
  if (missing.length) throw Error('以下输入缺失或版本不符，未构建\n' + missing.join('\n'));
  const original = inside(root, path.join(folder, page));
  console.log('已核对 ' + chosen.length + ' 项构建输入。');
  console.log(matches(original, version.output.sha256)
    ? '现有网页与 v10 一致。' : '现有网页缺失或已变化，可以恢复到新目录。');
  if (mode === '--check') return;

  // Recreate the original relative layout in an isolated directory. Extra files
  // in the live assets folders must not change the result of a later restore.
  const temp = fs.mkdtempSync(path.join(root, '.v10-build-'));
  try {
    for (const {name, file, sha} of chosen) {
      const dst = inside(temp, name);
      fs.mkdirSync(path.dirname(dst), {recursive: true});
      fs.copyFileSync(file, dst, fs.constants.COPYFILE_EXCL);
      if (!matches(dst, sha)) throw Error('输入在恢复过程中发生变化 ' + name);
    }
    const src = inside(temp, folder + '/制作');
    fs.mkdirSync(path.join(src, '验收'), {recursive: true});
    execFileSync(process.execPath, [path.join(src, 'build.cjs')], {cwd: src});
    const result = inside(temp, path.join(folder, page));
    if (fs.statSync(result).size !== version.output.bytes || !matches(result, version.output.sha256))
      throw Error('恢复结果与 v10 不一致，未交付。');
    const output = path.join(fs.mkdtempSync(path.join(root, 'v10_恢复_')), page);
    fs.copyFileSync(result, output, fs.constants.COPYFILE_EXCL);
    if (!matches(output, version.output.sha256)) throw Error('输出副本校验失败。');
    console.log('已还原 v10，原版保持不变。');
    console.log(output);
  } finally {
    // Only the private scratch directory created by this call can be removed.
    if (path.dirname(temp) === root && /^\.v10-build-[A-Za-z0-9_-]{6}$/.test(path.basename(temp)) &&
        fs.realpathSync(temp) === temp) fs.rmSync(temp, {recursive: true});
  }
}

try { restore(); } catch (e) { console.error(e.message); process.exitCode = 1; }
