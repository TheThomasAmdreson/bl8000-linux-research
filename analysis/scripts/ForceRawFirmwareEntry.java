// Mark and disassemble an explicitly supplied raw firmware entry address.
//@category BL8000

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;

public class ForceRawFirmwareEntry extends GhidraScript {
	@Override
	public void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 1) {
			printerr("Usage: ForceRawFirmwareEntry.java <hex-address>");
			return;
		}
		String value = args[0].replaceFirst("^0[xX]", "");
		Address entry = toAddr(Long.parseUnsignedLong(value, 16));
		boolean decoded = disassemble(entry);
		Function function = getFunctionAt(entry);
		if (function == null)
			function = createFunction(entry, "firmware_entry");
		println("entry=" + entry + " decoded=" + decoded + " function="
			+ (function == null ? "none" : function.getEntryPoint()));
	}
}
