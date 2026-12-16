// Export pseudocode and raw instructions for one address in an already
// analyzed Ghidra project. Intended for bounded, read-only follow-up audits.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class ExportGhidraFunction extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 2) {
			printerr("Usage: ExportGhidraFunction.java <output-file> <entry-address>");
			return;
		}
		Address address = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[1]);
		Function function = currentProgram.getFunctionManager().getFunctionAt(address);
		if (function == null) {
			Function containing = currentProgram.getFunctionManager()
				.getFunctionContaining(address);
			if (containing == null) {
				printerr("No function at or containing " + address);
				return;
			}
			function = containing;
		}
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(
				new FileOutputStream(args[0]), "UTF-8"))) {
			out.println("program=" + currentProgram.getName());
			out.println("entry=" + function.getEntryPoint());
			out.println("name=" + function.getName(true));
			out.println("body=" + function.getBody());
			out.println("--- pseudocode ---");
			DecompInterface decompiler = new DecompInterface();
			decompiler.openProgram(currentProgram);
			DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
			if (result != null && result.decompileCompleted() &&
					result.getDecompiledFunction() != null) {
				out.println(result.getDecompiledFunction().getC());
			} else {
				out.println("<decompile failed: " +
					(result == null ? "null result" : result.getErrorMessage()) + ">");
			}
			decompiler.dispose();
			out.println("--- instructions ---");
			InstructionIterator instructions = currentProgram.getListing()
				.getInstructions(function.getBody(), true);
			while (instructions.hasNext()) {
				Instruction instruction = instructions.next();
				out.println(instruction.getAddress() + "  " + instruction);
			}
		}
	}
}
