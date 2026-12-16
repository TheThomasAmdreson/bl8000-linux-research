import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class XrefSc8541 extends GhidraScript {
    @Override
    public void run() throws Exception {
        long[] offsets = {0x4182d8f5L, 0x417cd299L, 0x4182d90aL,
                          0x4188c338L, 0x41926529L, 0x4192653cL};
        for (long offset : offsets) {
            Address a = toAddr(offset);
            println("\nTARGET " + a + " " + getDataAt(a));
            ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(a);
            while (refs.hasNext()) {
                Reference r = refs.next();
                Function f = getFunctionContaining(r.getFromAddress());
                println("REF " + r.getFromAddress() + " FUNCTION " +
                    (f == null ? "none" : f.getEntryPoint() + " " + f.getName()));
            }
        }
    }
}
