import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Data;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class InspectGhidraAddresses extends GhidraScript {
	@Override
	protected void run() throws Exception {
		for (String arg : getScriptArgs()) {
			Address a = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(arg);
			println("=== " + a + " ===");
			Instruction ins = currentProgram.getListing().getInstructionAt(a);
			Data data = currentProgram.getListing().getDataAt(a);
			println("instruction=" + (ins == null ? "<none>" : ins.toString()));
			println("data=" + (data == null ? "<none>" : data.toString()));
			int len = 96;
			byte[] bytes = new byte[len];
			int n = currentProgram.getMemory().getBytes(a, bytes);
			StringBuilder hex = new StringBuilder();
			for (int i = 0; i < n; i++) hex.append(String.format("%02x", bytes[i] & 0xff));
			println("bytes_read=" + n + " hex=" + hex);
			ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(a);
			while (refs.hasNext()) {
				Reference r = refs.next();
				println("xref-from=" + r.getFromAddress() + " type=" + r.getReferenceType());
			}
		}
	}
}
