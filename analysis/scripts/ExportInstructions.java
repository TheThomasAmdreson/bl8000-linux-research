import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

/** Export instructions in an already-analyzed function without modifying the project. */
public class ExportInstructions extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 2) {
			printerr("Usage: ExportInstructions.java <output-file> <entry-address>");
			return;
		}
		Address entry = currentProgram.getAddressFactory().getDefaultAddressSpace()
			.getAddress(args[1]);
		Function function = currentProgram.getFunctionManager().getFunctionAt(entry);
		if (function == null) {
			printerr("No saved function at " + entry);
			return;
		}
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(
				new FileOutputStream(args[0]), "UTF-8"))) {
			out.println("program=" + currentProgram.getName());
			out.println("entry=" + function.getEntryPoint());
			out.println("name=" + function.getName(true));
			out.println("body=" + function.getBody());
			InstructionIterator instructions = currentProgram.getListing()
				.getInstructions(function.getBody(), true);
			while (instructions.hasNext()) {
				monitor.checkCancelled();
				Instruction instruction = instructions.next();
				StringBuilder bytes = new StringBuilder();
				for (byte value : instruction.getBytes())
					bytes.append(String.format("%02x", value & 0xff));
				out.printf("%s  %s  bytes=%s%n", instruction.getAddress(),
					instruction, bytes);
			}
		}
	}
}
