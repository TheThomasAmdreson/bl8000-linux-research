// Read-only instruction export for a bounded address range, including code
// where the retained program has no Function object at the exact entry.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import java.io.PrintWriter;

public class ExportGhidraAddressWindow extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 3)
			throw new IllegalArgumentException("<output-file> <start-va> <end-va>");
		Address start = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[1]);
		Address end = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[2]);
		if (end.compareTo(start) < 0)
			throw new IllegalArgumentException("end precedes start");
		try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			out.println("range=" + start + ".." + end);
			Function containing = currentProgram.getFunctionManager()
				.getFunctionContaining(start);
			out.println("containing_function=" +
				(containing == null ? "<none>" : containing.getName(true)));
			InstructionIterator it = currentProgram.getListing()
				.getInstructions(new AddressSet(start, end), true);
			while (it.hasNext()) {
				Instruction instruction = it.next();
				out.println(instruction.getAddress() + "  " + instruction);
			}
		}
	}
}
