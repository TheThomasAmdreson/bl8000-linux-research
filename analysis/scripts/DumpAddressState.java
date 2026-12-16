import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Data;

public class DumpAddressState extends GhidraScript {
	@Override
	protected void run() throws Exception {
		for (String arg : getScriptArgs()) {
			Address address = currentProgram.getAddressFactory()
				.getDefaultAddressSpace().getAddress(arg);
			println("==== state at " + address + " ====");
			Data data = currentProgram.getListing().getDataContaining(address);
			println("data=" + (data == null ? "<undefined>" :
				data.getDataType().getName() + " length=" + data.getLength()));
			for (int i = 0; i < 16; i++) {
				Address current = address.add(i);
				try {
					println(current + " byte=0x" +
						Integer.toHexString(currentProgram.getMemory()
							.getByte(current) & 0xff));
				} catch (Exception e) {
					println(current + " <unmapped>");
				}
			}
		}
	}
}
