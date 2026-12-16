import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.File;
import java.io.FileWriter;
import java.io.PrintWriter;

public class ExportBl8000PowerFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        File outDir = new File("/home/Twin/phone/blackview/linux-port-bl8000/analysis/vendor-artifacts/bl8000/reconstructed/power");
        outDir.mkdirs();
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        String[][] funcs = {
            {"0xffffff8008c06840", "mt_power_off"},
            {"0xffffff8008c05268", "mt6358_power_off"},
            {"0xffffff80082039d4", "machine_power_off"},
            {"0xffffff800825c100", "kernel_power_off"},
            {"0xffffff8008e5b19c", "psci_sys_poweroff"},
            {"0xffffff80087dfda4", "mtk_dsi_poweroff"},
            {"0xffffff8008db6f48", "reboot_mode_notify"},
            {"0xffffff800812ecfc", "syscon_reboot_mode_write"},
            {"0xffffff80081401bc", "mtk_wdt_restart"}
        };
        for (String[] item : funcs) {
            Address addr = toAddr(item[0]);
            Function f = currentProgram.getFunctionManager().getFunctionAt(addr);
            if (f == null) {
                disassemble(addr);
                f = createFunction(addr, item[1]);
            }
            try (PrintWriter w = new PrintWriter(new FileWriter(new File(outDir, item[1] + ".c")))) {
                w.println("/* Decompiled from vendor-4.19.Image sha256=d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35 */");
                w.println("/* Function address: " + addr + " */");
                if (f == null) {
                    w.println("/* Function creation failed */");
                    continue;
                }
                w.println("/* Function body: " + f.getBody() + " */");
                DecompileResults result = decomp.decompileFunction(f, 120, monitor);
                if (result != null && result.decompileCompleted())
                    w.println(result.getDecompiledFunction().getC());
                else
                    w.println("/* Decompile failed: " + (result == null ? "null" : result.getErrorMessage()) + " */");
            }
        }
        decomp.dispose();
    }
}
