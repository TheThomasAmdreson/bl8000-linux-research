import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class DumpBl8000PowerXrefs extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[][] targets = {
            {"0xffffff800a0e12a0", "pm_power_off"},
            {"0xffffff800a0e2ad0", "pm_power_off_prepare"},
            {"0xffffff8008c06840", "mt_power_off"},
            {"0xffffff8008c05268", "mt6358_power_off"},
            {"0xffffff8008e5b19c", "psci_sys_poweroff"},
            {"0xffffff8008db6f48", "reboot_mode_notify"},
            {"0xffffff800812ecfc", "syscon_reboot_mode_write"}
        };
        for (String[] target : targets) {
            Address addr = toAddr(target[0]);
            println("===== xrefs to " + target[1] + " @ " + addr + " =====");
            ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(addr);
            boolean any = false;
            while (refs.hasNext()) {
                any = true;
                Reference ref = refs.next();
                Address from = ref.getFromAddress();
                Function f = currentProgram.getFunctionManager().getFunctionContaining(from);
                println(from + " " + ref.getReferenceType() + " function=" + (f == null ? "<none>" : f.getName()));
            }
            if (!any) println("NO REFERENCES IN CURRENT ANALYSIS DATABASE");
        }
    }
}
