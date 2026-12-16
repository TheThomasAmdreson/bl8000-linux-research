// Read-only helper for extracting pseudocode from an already analyzed Ghidra project.
// Run via analyzeHeadless -process ... -noanalysis -postScript ExportDecompilation.java <out> <function>...
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.address.Address;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class ExportDecompilation extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length < 2) {
			println("Usage: <output-file> <function-name> [function-name ...]");
			return;
		}

		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		try (PrintWriter out = new PrintWriter(
				new OutputStreamWriter(new FileOutputStream(args[0]), "UTF-8"))) {
			for (int i = 1; i < args.length; i++) {
				String wanted = args[i];
				Function found = null;
				if (wanted.startsWith("0x")) {
					Address address = currentProgram.getAddressFactory().getDefaultAddressSpace()
						.getAddress(wanted);
					found = currentProgram.getFunctionManager().getFunctionAt(address);
					if (found == null) {
						found = currentProgram.getFunctionManager().getFunctionContaining(address);
					}
				} else {
					FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
					while (functions.hasNext()) {
						Function function = functions.next();
						if (function.getName().equals(wanted) || function.getName(true).equals(wanted)) {
							found = function;
							break;
						}
					}
				}

				out.println("// ===== " + wanted + " =====");
				if (found == null) {
					out.println("// FUNCTION NOT FOUND IN SAVED PROGRAM");
					continue;
				}
				out.println("// entry=" + found.getEntryPoint() + " body=" + found.getBody());
				DecompileResults result = decompiler.decompileFunction(found, 120, monitor);
				if (!result.decompileCompleted() || result.getDecompiledFunction() == null) {
					out.println("// DECOMPILE FAILED: " + result.getErrorMessage());
				} else {
					out.println(result.getDecompiledFunction().getC());
				}
				out.flush();
			}
		} finally {
			decompiler.dispose();
		}
	}
}
