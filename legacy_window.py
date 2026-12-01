import json, zipfile
from pathlib import Path
from itertools import islice
from PyQt6.QtWidgets import QMainWindow, QFileDialog, QMessageBox, QInputDialog
from jsav import load,walk,differences,joaat,typed_equal
from validation import validate_export, write_new_file
from inventory import BLOCK, records, set_currency
from accounts import accounts, set_total
from names import label as slot_label, display as display_name
from hashdb_structure_data import SAVE_KEYS, SAVE_SECTIONS
from world import coords, set_coords, clock, set_clock
from datetime import datetime
from world_index import report as world_report
from progression import report as progression_report
from discovery import report as discovery_report
from structural_research import report as structural_report
from binary_research import report as binary_report
from typed_research import compare as typed_report
from forensic import package_report, cross_refs, duplicate_report, compare_states
from mapping import audit
from deep_mapping import index as deep_index, report as deep_report
from research import AMMO, ammo_rows, set_ammo, refill, export_package, catalog
from PyQt6.QtWidgets import QTableWidgetItem

LABELS={**SAVE_SECTIONS,0xd3f59a5e:'Inventory research',0xe528fe31:'Location candidate (code)',0xec2a7ce9:'Location candidate (script)',0x765fb4e3:'Clock candidate'}
class Window(QMainWindow):
    def require_staged(self,all_slots=False,slots=None):
        if slots is None:
            slots=(self.slots.currentText(),)
        if any(all_slots or name in slots for name,h in self.drafts):
            raise ValueError('Unstaged JSON drafts exist. Return to their blocks and Stage JSON before exporting or using specialized editors.')
    def closeEvent(self,event):
        if self.drafts or any(s.edits for s in self.saves.values()):
            if QMessageBox.question(self,'Close editor?','Staged edits and unstaged drafts will be lost. Close?')!=QMessageBox.StandardButton.Yes:
                event.ignore();return
        event.accept()
    def error(self,e):QMessageBox.warning(self,'Vice Save Editor',str(e))
    def open(self):
        p,_=QFileDialog.getOpenFileName(self,'Open decrypted save',self.settings.value('folder',''),'All files (*)')
        if not p:return
        if (self.drafts or any(s.edits for s in self.saves.values())) and QMessageBox.question(self,'Discard edits?','Discard all staged edits?')!=QMessageBox.StandardButton.Yes:return
        try:
            saves=load(p)
            if not saves:raise ValueError('No JSAV files found')
            self.saves=saves;self.drafts.clear();self.source=Path(p);self.settings.setValue('folder',str(self.source.parent));self.slots.blockSignals(True);self.slots.clear();self.slots.addItems(saves);self.slots.blockSignals(False);self.slot()
        except Exception as e:self.error(e)
    def current(self):return self.saves[self.slots.currentText()]
    def slot(self,*_):
        if not self.saves:return
        self.inv_slot=None;self.inv_rows=[];self.inv.setRowCount(0)
    def audit_inventory(self):
        if not self.saves:return
        try:
            result=audit(self.current())
            _, result['serialization_groups']=deep_index(self.current())
            self.results.setPlainText(json.dumps(result,indent=2));self.tabs.setCurrentIndex(1)
        except Exception as e:self.error(e)
    def forensics(self):
        if not self.saves:return
        try:
            s=self.current();result={'cross_block_references':cross_refs(s),'duplicate_keys':duplicate_report(s)}
            if zipfile.is_zipfile(self.source):result['original_package']=package_report(self.source)
            result['indexed_world_comparison']={n:world_report(s,v) for n,v in self.saves.items() if v is not s}
            result['packed_state_comparison']={n:progression_report(s,v) for n,v in self.saves.items() if v is not s}
            result['automatic_table_discovery']={n:discovery_report(s,v) for n,v in self.saves.items() if v is not s}
            result['current_staged_size']=len(s.build())
            result['size_change']=len(s.build())-len(s.raw)
            result['catalog_comparison']={n:compare_states(s,v) for n,v in self.saves.items() if v is not s}
            self.results.setPlainText(json.dumps(result,indent=2));self.tabs.setCurrentIndex(1)
        except Exception as e:self.error(e)
    def deep_research(self):
        if not self.saves:return
        try:
            s=self.current()
            result={n:{'structural':structural_report(s,v),'typed':typed_report(s,v),'binary':binary_report(s,v)} for n,v in self.saves.items() if v is not s}
            if not result:raise ValueError('Open an archive with at least two JSAV snapshots')
            self.results.setPlainText(json.dumps(result,indent=2));self.tabs.setCurrentIndex(1)
        except Exception as e:self.error(e)
    def export(self):
        if not self.saves:return
        try:
            self.require_staged();s=self.current();p,_=QFileDialog.getSaveFileName(self,'Export staged JSAV',str(self.source.parent/('edited_'+Path(self.slots.currentText()).name)))
            if not p:return
            p=Path(p)
            if p.exists():raise ValueError('Choose a new filename; existing files are protected')
            data=validate_export(s)
            write_new_file(p,data)
            self.statusBar().showMessage('Exported and structurally validated. Console compatibility untested.')
        except Exception as e:self.error(e)
    def compare(self):
        if not self.saves:return
        options=[x for x in self.saves if x!=self.slots.currentText()];other=None
        if options:
            name,ok=QInputDialog.getItem(self,'Compare','Compare against:',options,editable=False)
            if ok:other=self.saves[name]
        else:
            p,_=QFileDialog.getOpenFileName(self,'Open comparison save')
            if p:
                try:other=next(iter(load(p).values()))
                except Exception as e:self.error(e)
        if other is None:return
        s=self.current();lines=[]
        try:
            lines.append("Full stable-ID inventory comparison:\n"+json.dumps(deep_report(s,other),indent=2))
        except Exception as e:
            lines.append(f"Inventory comparison unavailable: {e}")
        for h in other.entries.keys()-s.entries.keys():lines.append(f'{h:08X}: only in comparison')
        for h in s.entries:
            if h not in other.entries:lines.append(f'{h:08X}: missing');continue
            a,b=s.block(h),other.block(h)
            if not typed_equal(a,b):
                lines.append(f'\n{h:08X} {LABELS.get(h, "")}');rows=list(islice(differences(a,b),101))
                for path,x,y in rows[:100]:lines.append(f'{path}: {str(x)[:150]} -> {str(y)[:150]}')
                if len(rows)>100:lines.append('... truncated at 100 differences per block')
        self.results.setPlainText('\n'.join(lines) or 'No changes');self.tabs.setCurrentIndex(1)
    def inventory(self):
        if not self.saves:return
        try:
            self.inv_rows=list(records(self.current().block(BLOCK)));self.inv_slot=self.slots.currentText()
            self.inv.setRowCount(len(self.inv_rows))
            for i,r in enumerate(self.inv_rows):
                for j,v in enumerate((r.group,r.section,r.uid,r.container,f'{r.item & 0xffffffff:08X}',display_name(r.item),slot_label(r.secondary),r.quantity)):
                    self.inv.setItem(i,j,QTableWidgetItem(str(v)))
            self.tabs.setCurrentWidget(self.inv);self.statusBar().showMessage(f'{len(self.inv_rows)} inventory records; labels and quantities experimental')
        except Exception as e:self.error(e)
    def cash(self):
        if not self.saves:return
        if self.inv_slot!=self.slots.currentText():self.inventory();return
        i=self.inv.currentRow()
        if i<0 or i>=len(self.inv_rows):return
        r=self.inv_rows[i]
        if r.label!='currency_cash':self.error('Select a currency_cash record first');return
        if QMessageBox.question(self,'Experimental change','This edits a raw currency quantity, not a verified account balance. Game limits may clamp it. Continue?')!=QMessageBox.StandardButton.Yes:return
        v,ok=QInputDialog.getText(self,'Currency quantity','New raw quantity:',text=str(r.quantity))
        if not ok:return
        try:
            self.require_staged();set_currency(self.current(),r,int(v));self.inventory();self.statusBar().showMessage('Currency edit staged. Export JSAV to save a separate copy.')
        except Exception as e:self.error(e)
    def accounts(self):
        if not self.saves:return
        try:
            self.require_staged();rows=accounts(self.current().block(BLOCK))
            labels=[f'Group {a.group} | {a.kind} | {a.total:,}' for a in rows]
            name,ok=QInputDialog.getItem(self,'Accounts (experimental)','Choose an account:',labels,editable=False)
            if not ok:return
            a=rows[labels.index(name)]
            value,ok=QInputDialog.getText(self,'Edit account','Wallet up to 20,000; bank reductions only. Minimum one per existing record.',text=str(a.total))
            if ok:
                set_total(self.current(),a,int(value));self.inventory();self.statusBar().showMessage('Account staged; console loading untested')
        except Exception as e:self.error(e)
    def world(self):
        if not self.saves:return
        try:
            self.require_staged();choice,ok=QInputDialog.getItem(self,'World candidates','Experimental field:', ['Coordinates (both copies)','Clock'],editable=False)
            if not ok:return
            s=self.current()
            if choice.startswith('Coordinates'):
                v,ok=QInputDialog.getText(self,'Coordinates','X, Y, Z (game acceptance untested):',text=', '.join(map(str,coords(s))))
                if ok:set_coords(s,tuple(map(float,v.split(','))))
            else:
                v,ok=QInputDialog.getText(self,'Clock','YYYY-MM-DD HH:MM:SS (candidate):',text=str(clock(s)))
                if ok:set_clock(s,datetime.fromisoformat(v))
            if ok:self.statusBar().showMessage('World edit staged; console loading untested')
        except Exception as e:self.error(e)
    def ammo(self):
        if not self.saves:return
        try:
            self.require_staged();s=self.current();rows=ammo_rows(s);labels=['Refill existing ammo to observed quantities']+[f'Group {r.group} | {AMMO[r.item&0xffffffff][0]} | {r.quantity} | ID {r.uid}' for r in rows]
            choice,ok=QInputDialog.getItem(self,'Experimental ammunition','Select record:',labels,editable=False)
            if not ok:return
            if choice==labels[0]:refill(s)
            else:
                r=rows[labels.index(choice)-1];v,ok=QInputDialog.getInt(self,'Ammo quantity','New quantity (observed range):',r.quantity,1,max(r.quantity,AMMO[r.item&0xffffffff][1]))
                if not ok:return
                set_ammo(s,r,v)
            self.inventory();self.statusBar().showMessage('Ammo staged; game acceptance untested')
        except Exception as e:self.error(e)
    def package(self):
        if not self.saves:return
        try:
            self.require_staged(all_slots=True)
            if not zipfile.is_zipfile(self.source):raise ValueError('Open a decrypted ZIP first')
            if QMessageBox.question(self,'Experimental ZIP','Exports all original members with edited JSAV payloads. External metadata is not rebuilt; encryption and console acceptance are untested. Continue?')!=QMessageBox.StandardButton.Yes:return
            p,_=QFileDialog.getSaveFileName(self,'Export decrypted ZIP',str(self.source.parent/'edited_save.zip'),'ZIP (*.zip)')
            if p:export_package(self.source,p,self.saves);self.statusBar().showMessage('Decrypted ZIP validated; not resigned')
        except Exception as e:self.error(e)
    def csv_export(self):
        if not self.saves:return
        try:
            from inventory import NAMES
            names=list(NAMES.values());p,_=QFileDialog.getOpenFileName(self,'Optional item name list (cancel for built-in names)','','Text (*.txt)')
            if p:names.extend(Path(p).read_text(encoding='utf-8-sig').splitlines())
            out,_=QFileDialog.getSaveFileName(self,'Export inventory CSV','inventory.csv','CSV (*.csv)')
            if out:
                with open(out,'x',encoding='utf-8',newline='') as f:f.write(catalog(self.current(),names))
        except Exception as e:self.error(e)
    def search(self):
        if not self.saves:return
        q,ok=QInputDialog.getText(self,'Search','Field, section or item name, decimal value, or hex hash:')
        if not ok or not q.strip():return
        q=q.strip()
        exact_value=None
        try:
            exact_value=int(q.removeprefix('$'),0)
            values={exact_value & 0xffffffff} if -(1<<31)<=exact_value<1<<32 else set()
        except ValueError:
            values={joaat(q)}
            for names in (SAVE_KEYS, SAVE_SECTIONS):
                values.update(h for h, name in names.items() if name.casefold() == q.casefold())
        raw_keys={f'$0x{h:08x}' for h in values}
        hex_values={f'0x{h:08x}' for h in values}
        lines=['Search value: '+(', '.join(sorted(hex_values)) if values else str(exact_value))]
        for h in self.current().entries:
            section=f'{h:08X} {LABELS.get(h, "")}'.rstrip()
            if h in values:
                lines.append(f'{section}: save section')
            found_fields=set()
            for path,x in walk(self.current().block(h)):
                for index, part in enumerate(path):
                    if isinstance(part,str) and part.lower() in raw_keys:
                        field_path=path[:index+1]
                        if field_path not in found_fields:
                            found_fields.add(field_path)
                            field=SAVE_KEYS.get(int(part[3:],16),part)
                            lines.append(f'{section}: {field} at {field_path}')
                if (type(x)==int and (x==exact_value or (-(1<<31)<=x<1<<32 and x & 0xffffffff in values))
                        or isinstance(x,str) and x.lower() in hex_values):
                    lines.append(f'{section}: {path} = {x}')
                if len(lines)>=500:break
            if len(lines)>=500:break
        self.results.setPlainText('\n'.join(lines));self.tabs.setCurrentIndex(1)
