import faulthandler, unittest
from collections import Counter
from bracing_optimizer.presentation.dialogs.support_design_settings_dialog import SupportDesignSettingsDialog as Editor
counts=Counter()
for name in ("sync_fields", "_select_form", "_select_page", "_select_zone", "_refresh_catalog", "_refresh_members"):
    original=getattr(Editor,name)
    def wrap(self,*args,_name=name,_original=original,**kwargs):
        counts[_name]+=1
        if counts[_name] < 8 or counts[_name] % 1000 == 0:
            print(_name, counts[_name], self.current_form, self.form_list.selection(), flush=True)
        if counts[_name]>3000:
            self.window.destroy()
            raise RuntimeError("event loop overflow")
        return _original(self,*args,**kwargs)
    setattr(Editor,name,wrap)
faulthandler.dump_traceback_later(25,exit=True)
unittest.main(module=None,argv=["unittest","tests.test_support_design_entry_gui.SupportDesignEntryGuiTests.test_review_gui_to_main_handoff_conflict_retry_append_and_replace","-v"])
