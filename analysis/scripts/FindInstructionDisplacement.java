// Read-only scan of an already analyzed Ghidra listing for a displacement.
// Invocation: <output-file> <start-address> <end-address> <operand-fragment>
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class FindInstructionDisplacement extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 4) {
			println("Usage: <output-file> <start-address> <end-address> <operand-fragment>");
			return;
		}
		Address start = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[1]);
		Address end = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[2]);
		String fragment = args[3].toLowerCase();
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(
				new FileOutputStream(args[0]), "UTF-8"))) {
			out.println("program=" + currentProgram.getName());
			out.println("range=" + start + ".." + end);
			out.println("operand_fragment=" + args[3]);
			InstructionIterator instructions = currentProgram.getListing()
				.getInstructions(start, true);
			int count = 0;
			while (instructions.hasNext()) {
				Instruction instruction = instructions.next();
				if (instruction.getAddress().compareTo(end) > 0)
					break;
				String rendered = instruction.toString();
				if (!rendered.toLowerCase().contains(fragment))
					continue;
				Function function = currentProgram.getFunctionManager()
					.getFunctionContaining(instruction.getAddress());
				out.println(instruction.getAddress() + " " +
					(function == null ? "<no-function>" : function.getName(true)) +
					" " + rendered);
				count++;
			}
			out.println("matches=" + count);
		}
	}
}
