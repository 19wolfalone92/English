#!/usr/bin/env python3
'''Generate an exact CI alignment diff on the pinned upstream tree; no network/write to source. Run before applying core patch.'''
import pathlib, subprocess, difflib, sys
root=pathlib.Path(sys.argv[1]); specs={
'scripts/verify_context.mjs':('16c046c402fe15ad5ee361b0cce205d8ca1c221e',[("'context_packs_r','context_checks'","'context_packs_r','context_packs_s','context_checks'"),("'context_checks_r','context'","'context_checks_r','context_checks_s','context'")]),
'scripts/verify_course.mjs':('b6665b9c4e2f5a0b0bca336d8d71ff1d669f6146',[("x.minutes,0),77","x.minutes,0),60"),("77-minute 8-stage","60-minute 8-stage")]),
'scripts/verify_studio.mjs':('89f1b8128a0644334530f9680f4e04b7f03242c9',[("abcdefghijklmnopqr","abcdefghijklmnopqrs"),("'context_checks_r','context'","'context_checks_r','context_checks_s','context'")]),
'scripts/verify_teacher.mjs':('87e559dd44e430d158d6eb1a80a36903a532de99',[("'teacher_rules.js','teacher.js'","'teacher_rules.js','teacher_language.js','teacher.js'")]),
'scripts/audit_course_depth.mjs':('67f5fd889bceea582359cb3a7d8de6869ed4058e',[("'context_packs_r.js',","'context_packs_r.js','context_packs_s.js',"),("'context_checks_r.js',","'context_checks_r.js','context_checks_s.js',")]),
'scripts/verify_context_apk.py':('4798412a8d772ce8f71cf994cd98b9e74b52ab4e',[("'context_packs_r.js','context_checks.js'","'context_packs_r.js','context_packs_s.js','context_checks.js'"),("'context_checks_r.js','teacher_rules.js'","'context_checks_r.js','context_checks_s.js','active_time.js','teacher_language.js','teacher_rules.js'")]),
'scripts/ui_context_test.py':('fae50028d7be7de255bded75c0012c90a9b1456b',[("len(packs)==143","len(packs)==153"),("143 contextual packages","153 contextual packages"),("143 audio files","153 audio files")])}
patch=[]
for name,(sha,replacements) in specs.items():
 p=root/name;actual=subprocess.check_output(['git','hash-object',str(p)],text=True).strip();assert actual==sha,(name,actual,sha)
 old=p.read_text();new=old
 for a,b in replacements:
  assert new.count(a)==1,(name,a);new=new.replace(a,b)
 patch.append('diff --git a/'+name+' b/'+name+'\n');patch.extend(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),'a/'+name,'b/'+name))
sys.stdout.write(''.join(patch))
