// Read-only export of already-analyzed functions in a VA range.
// Usage: <output> <start-va> <end-va>
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class ExportRangeDecompilation extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 3) throw new IllegalArgumentException("<output> <start-va> <end-va>");
		Address start = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(args[1]);
		Address end = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(args[2]);
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(new FileOutputStream(args[0]), "UTF-8"))) {
			FunctionIterator it = currentProgram.getFunctionManager().getFunctions(start, true);
			while (it.hasNext()) {
				Function f = it.next();
				if (f.getEntryPoint().compareTo(end) > 0) break;
				out.println("// ===== " + f.getEntryPoint() + " " + f.getName() + " =====");
				DecompileResults result = decompiler.decompileFunction(f, 120, monitor);
				if (result.decompileCompleted() && result.getDecompiledFunction() != null)
					out.println(result.getDecompiledFunction().getC());
				else out.println("// DECOMPILE FAILED: " + result.getErrorMessage());
				out.flush();
			}
		} finally { decompiler.dispose(); }
	}
}
