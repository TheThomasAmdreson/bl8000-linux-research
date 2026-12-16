// Read-only inspection of instructions already present in an analyzed listing.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;

public class InspectGhidraAddress extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 2) {
			printerr("Usage: InspectGhidraAddress.java <output-file> <entry-address>");
			return;
		}
		Address address = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[1]);
		try (java.io.PrintWriter out = new java.io.PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			out.println("address=" + address);
			out.println("function=" + currentProgram.getFunctionManager()
				.getFunctionAt(address));
			Listing listing = currentProgram.getListing();
			Instruction instruction = listing.getInstructionAt(address);
			if (instruction == null)
				instruction = listing.getInstructionAfter(address);
			int count = 0;
			while (instruction != null && count++ < 512) {
				out.println(instruction.getAddress() + "  " + instruction);
				instruction = listing.getInstructionAfter(instruction.getAddress());
			}
		}
	}
}
