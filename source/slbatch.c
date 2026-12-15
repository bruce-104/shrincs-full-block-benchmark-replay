/* Local SHRINCS research prototype, fixed to aba7b302. Synthetic test keys only.
 * Each call owns its digest contexts. No global key, node or counter cache.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>
#include <openssl/evp.h>
#include <openssl/crypto.h>

enum { N=16, COUNT=35, STEPS=15, K=10, HEIGHT=13, ADDR=22, PREFIX=64, HEAD=14 };
enum { TW_HASH=0, FORS_TREE=3, TW_PRF=5, FORS_PRF=6 };
typedef unsigned char byte;

typedef struct {
    EVP_MD *md;
    EVP_MD_CTX *seed, *work;
#ifdef TRACE_INPUTS
    EVP_MD_CTX *trace;
    Py_ssize_t count;
#endif
    byte buffer[PREFIX+ADDR+2*N];
    byte digest[EVP_MAX_MD_SIZE];
    const byte *sk, *prf, *op;
} Batch;

static void close_batch(Batch *b) {
    EVP_MD_CTX_free(b->work);
    EVP_MD_CTX_free(b->seed);
#ifdef TRACE_INPUTS
    EVP_MD_CTX_free(b->trace);
#endif
    EVP_MD_free(b->md);
    OPENSSL_cleanse(b, sizeof(*b));
}

static int start_batch(Batch *b, PyObject *sk, PyObject *pk, PyObject *prf,
                       PyObject *op, int is_fors) {
    const byte zero[8]={0};
    if (PyBytes_GET_SIZE(sk)!=N || PyBytes_GET_SIZE(pk)!=N ||
        PyBytes_GET_SIZE(prf)!=ADDR || PyBytes_GET_SIZE(op)!=ADDR) {
        PyErr_SetString(PyExc_ValueError, "Expected 16-byte seeds and 22-byte addresses");
        return 0;
    }
    b->sk=(const byte *)PyBytes_AS_STRING(sk);
    b->prf=(const byte *)PyBytes_AS_STRING(prf);
    b->op=(const byte *)PyBytes_AS_STRING(op);
    if (b->prf[9]!=(is_fors ? FORS_PRF : TW_PRF) ||
        b->op[9]!=(is_fors ? FORS_TREE : TW_HASH) ||
        memcmp(b->prf,b->op,9) || memcmp(b->prf+10,b->op+10,4) ||
        memcmp(b->prf+HEAD,zero,8) || memcmp(b->op+HEAD,zero,8)) {
        PyErr_SetString(PyExc_ValueError, "Inconsistent address domain, keypair or suffix");
        return 0;
    }
    /* Batch is zero-initialized, leaving 48 bytes of zero padding. */
    memcpy(b->buffer,PyBytes_AS_STRING(pk),N);
    b->md=EVP_MD_fetch(NULL,"SHA256",NULL);
    b->work=EVP_MD_CTX_new();
    if (!b->md || EVP_MD_get_size(b->md)!=32 || !b->work) return 0;
#ifdef TRACE_INPUTS
    b->trace=EVP_MD_CTX_new();
    if (!b->trace || EVP_DigestInit_ex2(b->trace,b->md,NULL)!=1) return 0;
#endif
#ifdef REHASH
    return EVP_DigestInit_ex2(b->work,b->md,NULL)==1;
#else
    b->seed=EVP_MD_CTX_new();
    return b->seed && EVP_DigestInit_ex2(b->seed,b->md,NULL)==1 &&
           EVP_DigestUpdate(b->seed,b->buffer,PREFIX)==1;
#endif
}

static inline void put32(byte *p, uint32_t value) {
    p[0]=(byte)(value>>24); p[1]=(byte)(value>>16);
    p[2]=(byte)(value>>8); p[3]=(byte)value;
}

/* Input is copied before the result is written, including in-place chain steps. */
static int hash_node(Batch *b, const byte *domain, uint32_t word2, uint32_t word3,
                     const byte *input, size_t n, byte *out) {
    byte *adrs=b->buffer+PREFIX;
    unsigned int written=0;
    if (n!=N && n!=2*N) return 0;
    memcpy(adrs,domain,HEAD);
    put32(adrs+HEAD,word2);
    put32(adrs+HEAD+4,word3);
    memcpy(adrs+ADDR,input,n);
#ifdef TRACE_INPUTS
    const byte length=(byte)(PREFIX+ADDR+n);
    if (EVP_DigestUpdate(b->trace,&length,1)!=1 ||
        EVP_DigestUpdate(b->trace,b->buffer,length)!=1) return 0;
    ++b->count;
#endif
#ifdef REHASH
    if (EVP_DigestInit_ex2(b->work,NULL,NULL)!=1 ||
        EVP_DigestUpdate(b->work,b->buffer,PREFIX+ADDR+n)!=1) return 0;
#else
    if (EVP_MD_CTX_copy_ex(b->work,b->seed)!=1 ||
        EVP_DigestUpdate(b->work,adrs,ADDR+n)!=1) return 0;
#endif
    if (EVP_DigestFinal_ex(b->work,b->digest,&written)!=1 || written!=32) return 0;
    memcpy(out,b->digest,N);
    return 1;
}

static int wots_tips(Batch *b, byte *out) {
#ifdef STEP_MAJOR
    for (unsigned i=0;i<COUNT;++i)
        if (!hash_node(b,b->prf,i,0,b->sk,N,out+i*N)) return 0;
    for (unsigned j=0;j<STEPS;++j)
        for (unsigned i=0;i<COUNT;++i)
            if (!hash_node(b,b->op,i,j,out+i*N,N,out+i*N)) return 0;
#else
    for (unsigned i=0;i<COUNT;++i) {
        byte *node=out+i*N;
        if (!hash_node(b,b->prf,i,0,b->sk,N,node)) return 0;
        for (unsigned j=0;j<STEPS;++j)
            if (!hash_node(b,b->op,i,j,node,N,node)) return 0;
    }
#endif
    return 1;
}

/* The global forest index is preserved through both child calls. Depth <= 13. */
static int fors_at(Batch *b, unsigned index, unsigned height, byte *out) {
    if (height>HEIGHT || index>=(unsigned)K<<(HEIGHT-height)) return 0;
    if (height==0)
        return hash_node(b,b->prf,0,index,b->sk,N,out) &&
               hash_node(b,b->op,0,index,out,N,out);
    byte children[2*N];
    int ok=fors_at(b,index*2,height-1,children) &&
           fors_at(b,index*2+1,height-1,children+N) &&
           hash_node(b,b->op,height,index,children,2*N,out);
    OPENSSL_cleanse(children,sizeof(children));
    return ok;
}

static PyObject *run_batch(PyObject *args, int is_fors) {
    PyObject *sk,*pk,*prf,*op,*result=NULL;
    int index=0,height=0;
    if (is_fors) {
        if (!PyArg_ParseTuple(args,"SSSSii:fors_node",&sk,&pk,&prf,&op,&index,&height))
            return NULL;
        if (height<0 || height>HEIGHT || index<0 || index>=(K<<(HEIGHT-height))) {
            PyErr_SetString(PyExc_ValueError,"FORS node outside the pinned forest");
            return NULL;
        }
    } else if (!PyArg_ParseTuple(args,"SSSS:wots_tips",&sk,&pk,&prf,&op)) return NULL;
    Batch b={0};
    byte out[N*COUNT]={0};
    const Py_ssize_t length=is_fors ? N : N*COUNT;
    if (!start_batch(&b,sk,pk,prf,op,is_fors)) goto done;
    if (!(is_fors ? fors_at(&b,(unsigned)index,(unsigned)height,out) : wots_tips(&b,out))) goto done;
#ifdef TRACE_INPUTS
    unsigned int written=0;
    if (EVP_DigestFinal_ex(b.trace,b.digest,&written)!=1 || written!=32) goto done;
    result=Py_BuildValue("(y#y#n)",(const char *)out,length,(const char *)b.digest,
                         (Py_ssize_t)written,b.count);
#else
    result=PyBytes_FromStringAndSize((const char *)out,length);
#endif
done:
    close_batch(&b);
    OPENSSL_cleanse(out,sizeof(out));
    if (!result && !PyErr_Occurred())
        PyErr_SetString(PyExc_RuntimeError,"Failed to compute SHRINCS SHA-256 batch");
    return result;
}
static PyObject *wots(PyObject *self, PyObject *args) {
    (void)self;
    return run_batch(args,0);
}
static PyObject *fors(PyObject *self, PyObject *args) {
    (void)self;
    return run_batch(args,1);
}
static PyMethodDef methods[]={
    {"wots_tips",wots,METH_VARARGS,"Return the 35 complete WOTS-TW chain tips."},
    {"fors_node",fors,METH_VARARGS,"Compute one bounded FORS subtree."},
    {NULL,NULL,0,NULL}
};
static struct PyModuleDef module={
    PyModuleDef_HEAD_INIT,
    .m_name="_slbatch", .m_doc="SHRINCS research batch helper", .m_size=0, .m_methods=methods
};
PyMODINIT_FUNC PyInit__slbatch(void) {
    PyObject *m=PyModule_Create(&module);
    if (m && PyModule_AddStringConstant(m,"openssl",OpenSSL_version(OPENSSL_VERSION))<0) {
        Py_DECREF(m);
        return NULL;
    }
    return m;
}
