// Reconstruct selected built-in GC6133 procedures from the saved BL8000 Image.
// Output is Ghidra pseudocode, not original vendor source.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.File;
import java.io.FileWriter;
import java.io.PrintWriter;

public class DecompileBl8000Gc6133 extends GhidraScript {
    private static final String[][] FUNCTIONS = {
        {"GC6133_MIPI_YUV_SensorInit", "0xffffff8008b4da90"},
        {"GC6133Open", "0xffffff8008b4daf0"},
        {"GC6133_Read_Shutter", "0xffffff8008b4e510"},
        {"GC6133_GetSensorID", "0xffffff8008b4e5a8"},
        {"open", "0xffffff8008b4e6c8"},
        {"get_info", "0xffffff8008b50100"},
        {"get_resolution", "0xffffff8008b501e8"},
        {"feature_control", "0xffffff8008b50264"},
        {"control", "0xffffff8008b511b8"},
        {"close", "0xffffff8008b536d0"},
        {"gc6133_otp_read_group", "0xffffff8008b53710"},
        {"gc6133_otp_read_sensor_info", "0xffffff8008b53880"}
    };
    private static final String[][] HELPERS = {
        {"iReadRegI2C", "0xffffff8008b3c29c"},
        {"iWriteRegI2C", "0xffffff8008b3c330"},
        {"printk", "0xffffff80082a7870"},
        {"__dynamic_pr_debug", "0xffffff8008673e60"},
        {"__stack_chk_fail", "0xffffff800822cdd8"}
    };

    @Override
    public void run() throws Exception {
        if (getScriptArgs().length != 1) {
            throw new IllegalArgumentException("usage: DecompileBl8000Gc6133.java <output.c>");
        }
        File output = new File(getScriptArgs()[0]);
        output.getParentFile().mkdirs();

        DecompInterface decompiler = new DecompInterface();
        decompiler.setOptions(new DecompileOptions());
        decompiler.openProgram(currentProgram);
        try (PrintWriter writer = new PrintWriter(new FileWriter(output))) {
            for (String[] helper : HELPERS) {
                Address address = toAddr(helper[1]);
                Function function = currentProgram.getFunctionManager().getFunctionAt(address);
                if (function == null) {
                    disassemble(address);
                    function = createFunction(address, helper[0]);
                }
                if (function != null && !function.getName().equals(helper[0])) {
                    function.setName(helper[0], SourceType.USER_DEFINED);
                }
            }
            writer.println("/* Ghidra 12.2 decompilation of BL8000 vendor Image.");
            writer.println(" * Reconstructed pseudocode, not original source. Image SHA-256:");
            writer.println(" * d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35");
            writer.println(" */");
            for (String[] item : FUNCTIONS) {
                monitor.checkCancelled();
                String name = item[0];
                Address entry = toAddr(item[1]);
                Function function = currentProgram.getFunctionManager().getFunctionAt(entry);
                if (function == null) {
                    disassemble(entry);
                    function = createFunction(entry, name);
                }
                writer.println("\n/* " + name + " @ " + entry + " */");
                if (function == null) {
                    writer.println("/* no function body recovered */");
                    continue;
                }
                DecompileResults result = decompiler.decompileFunction(function, 90, monitor);
                if (result.decompileCompleted() && result.getDecompiledFunction() != null) {
                    String pseudo = result.getDecompiledFunction().getC();
                    pseudo = pseudo.replace("func_0xffffff8008b3c29c", "iReadRegI2C");
                    pseudo = pseudo.replace("func_0xffffff8008b3c330", "iWriteRegI2C");
                    pseudo = pseudo.replace("func_0xffffff80082a7870", "printk");
                    pseudo = pseudo.replace("func_0xffffff8008673e60", "__dynamic_pr_debug");
                    pseudo = pseudo.replace("func_0xffffff800822cdd8", "__stack_chk_fail");
                    pseudo = pseudo.replace("func_0xffffff8008b42668", "set_shutter");
                    pseudo = pseudo.replace("func_0xffffff8008b4332c", "streaming_control");
                    pseudo = pseudo.replace("func_0xffffff8008b48b58", "preview");
                    pseudo = pseudo.replace("func_0xffffff8009224ee8", "__delay");
                    pseudo = pseudo.replace("func_0xffffff8009242b58", "_raw_spin_lock");
                    pseudo = pseudo.replace("func_0xffffff8009242cac", "_raw_spin_unlock");
                    pseudo = pseudo.replace("func_0xffffff8008b53710", "gc6133_otp_read_group");
                    pseudo = pseudo.replace("func_0xffffff8008b53880", "gc6133_otp_read_sensor_info");
                    writer.println(pseudo);
                } else {
                    writer.println("/* decompiler failure: " + result.getErrorMessage() + " */");
                }
                writer.flush();
            }
        } finally {
            decompiler.dispose();
        }
    }
}
