import unittest
from pathlib import Path
import tempfile
import numpy as np
from scripts.r150 import native_io as io

class NativeIOTests(unittest.TestCase):
    def test_sample_trace_and_log_definitions_and_rejections(self):
        cols=['e_x','e_y','e_z','weight','b3','b4','m0','mean_log_t','variance','y_m']
        cols += [c+'_'+s for c in io.CARRIERS for _,_,s in io.PAIRS]
        row=np.array([0,0,1,4*np.pi,1,1,1,0,0,0]+[.5,.5,0,0,0,0]*3+[0]*12,float)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'sample.tsv'
            def save():np.savetxt(p,[row],header='\t'.join(cols),comments='')
            save();a=io.read_samples(p);self.assertEqual(len(a),1)
            for column,value in [('b3',2),('variance',.1),('weight',-1),('e_z',2),('m0',0)]:
                index=cols.index(column);old=row[index];row[index]=value;save()
                with self.assertRaises(ValueError):io.read_samples(p)
                row[index]=old
    def test_compact_structured_roundtrip_and_no_overwrite(self):
        a=np.array([(1.,2.),(3.,4.)],dtype=[('x','f8'),('y','f8')])
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'compact.npz';io.write_compact(p,{'test':a})
            with self.assertRaises(FileExistsError):io.write_compact(p,{'test':a})
    def test_duplicate_metadata_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'run';p.write_text('observer_frame=host\nobserver_frame=normal\n')
            with self.assertRaises(ValueError):io.read_run(p)

if __name__=='__main__':unittest.main()
