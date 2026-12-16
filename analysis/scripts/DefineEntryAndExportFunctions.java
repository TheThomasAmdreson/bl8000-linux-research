import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

/** Define missing KALLSYMS-confirmed entries without clearing neighboring code. */
public class DefineEntryAndExportFunctions extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length < 2) {
			println("Usage: <output-file> <entry-address>...");
			return;
		}
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(
				new FileOutputStream(args[0]), "UTF-8"))) {
			for (int i = 1; i < args.length; i++) {
				Address address = currentProgram.getAddressFactory().getDefaultAddressSpace()
					.getAddress(args[i]);
				Function function = currentProgram.getFunctionManager().getFunctionAt(address);
				if (function == null) {
					disassemble(address);
					function = createFunction(address, null);
				}
				out.println("// ===== " + address + " =====");
				if (function == null) {
					out.println("// FUNCTION CREATION FAILED");
					continue;
				}
				out.println("// entry=" + function.getEntryPoint() + " body=" + function.getBody());
				DecompileResults result = decompiler.decompileFunction(function, 120, monitor);
				if (!result.decompileCompleted() || result.getDecompiledFunction() == null)
					out.println("// DECOMPILE FAILED: " + result.getErrorMessage());
				else
					out.println(result.getDecompiledFunction().getC());
				out.flush();
			}
		}
		finally {
			decompiler.dispose();
		}
	}
}
