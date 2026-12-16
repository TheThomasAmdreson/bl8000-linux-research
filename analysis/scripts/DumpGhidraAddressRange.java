import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;

public class DumpGhidraAddressRange extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 2) throw new IllegalArgumentException("<start-va> <length-hex>");
		Address start = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(args[0]);
		long length = Long.parseLong(args[1].replaceFirst("^0x", ""), 16);
		Address end = start.add(length - 1);
		println("range=" + start + ".." + end + " bytes=" + length);
		InstructionIterator it = currentProgram.getListing().getInstructions(new AddressSet(start, end), true);
		while (it.hasNext()) {
			Instruction ins = it.next();
			println(ins.getAddress() + "  " + ins + "  flow=" + ins.getFlowType());
		}
	}
}
