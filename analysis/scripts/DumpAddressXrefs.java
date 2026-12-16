// Read-only references to exact addresses, including possible bug-table entries.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class DumpAddressXrefs extends GhidraScript {
	@Override
	public void run() throws Exception {
		for (String arg : getScriptArgs()) {
			Address target = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(arg);
			println("ADDRESS " + target);
			ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(target);
			while (refs.hasNext()) {
				Reference ref = refs.next();
				println("REF " + ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
				byte[] bytes = new byte[8];
				int count = currentProgram.getMemory().getBytes(ref.getFromAddress(), bytes);
				StringBuilder hex = new StringBuilder();
				for (int i = 0; i < count; i++) {
					hex.append(String.format("%02x", bytes[i] & 0xff));
				}
				println("SOURCE_BYTES " + ref.getFromAddress() + " " + hex);
			}
		}
	}
}
