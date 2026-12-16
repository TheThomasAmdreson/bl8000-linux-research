import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

/** Define selected previously-unbounded callback entries in a disposable project copy. */
public class DefineAndExportFunctions extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length < 2) {
			println("Usage: <output-file> <address>...");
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
					clearListing(address, address.add(0x80));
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
				if (result.getDecompiledFunction() == null)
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
