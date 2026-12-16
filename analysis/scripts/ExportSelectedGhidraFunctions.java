// Read-only pseudocode and instruction export for selected exact Image entries.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class ExportSelectedGhidraFunctions extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length < 2) throw new IllegalArgumentException("<output-file> <entry-va>...");
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(
				new FileOutputStream(args[0]), "UTF-8"))) {
			out.println("program=" + currentProgram.getName());
			for (int i = 1; i < args.length; i++) {
				Address address = currentProgram.getAddressFactory()
					.getDefaultAddressSpace().getAddress(args[i]);
				Function function = currentProgram.getFunctionManager().getFunctionAt(address);
				if (function == null) {
					out.println("NO_FUNCTION entry=" + address);
					continue;
				}
				out.println("\n===== entry=" + function.getEntryPoint() + " name=" +
					function.getName(true) + " body=" + function.getBody() + " =====");
				DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
				if (result != null && result.decompileCompleted() &&
					result.getDecompiledFunction() != null)
					out.println(result.getDecompiledFunction().getC());
				else out.println("<decompile failed: " +
					(result == null ? "null result" : result.getErrorMessage()) + ">");
				out.println("--- instructions ---");
				InstructionIterator it = currentProgram.getListing()
					.getInstructions(function.getBody(), true);
				while (it.hasNext()) {
					Instruction instruction = it.next();
					out.println(instruction.getAddress() + "  " + instruction);
				}
				out.flush();
			}
		} finally {
			decompiler.dispose();
		}
	}
}
